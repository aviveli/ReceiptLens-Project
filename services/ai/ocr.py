"""Read printed totals, currencies, and dates with Tesseract and regex rules."""

import logging
import re
import subprocess
from datetime import date
from decimal import Decimal

from iso4217 import Currency

from services.ai.extraction import SecondReading

_LOGGER = logging.getLogger(__name__)
_TOTAL_LINE = re.compile(
    r"^\s*(?:grand\s+total|amount\s+(?:due|payable)|"
    r"total\s+(?:amount(?:\s+due)?|due|bayar|pembayaran)|jumlah\s+bayar|total)\b"
    r"\s*[:=]?\s*(?P<value>.*?)\s*$",
    re.IGNORECASE,
)
_CURRENCIES = {currency.code: currency.exponent for currency in Currency}
_CURRENCY_LINE = re.compile(r"^\s*currency\s*[:=]\s*([a-z]{3})\s*$", re.I)
_CURRENCY_PREFIX = re.compile(r"^(?:(?P<code>[a-z]{3}|rp\.?)|[$\u20ac\u00a3\u00a5])\s*(?=-?[0-9])", re.I)
_UNAMBIGUOUS_SYMBOLS = {"\u20ac": "EUR", "\u00a3": "GBP"}
_INTEGER = re.compile(r"[0-9]+|[0-9]{1,3}(?P<sep>[., ])[0-9]{3}(?:(?P=sep)[0-9]{3})*")
_TRANSACTION_DATE = re.compile(r"^\s*(?:date|(?:receipt|transaction|purchase)\s+date|tanggal)\b", re.I)
_OTHER_DATE = re.compile(r"\b(?:expires?|expiry|expiration|valid\s+(?:until|through)|due\s+date|best\s+before)\b", re.I)
_DATE = re.compile(
    r"(?<![\w./-])(?P<first>[0-9]{4}|[0-9]{1,2})(?P<sep>[-/.])"
    r"(?P<second>[0-9]{1,2})(?P=sep)(?P<third>[0-9]{4}|[0-9]{1,2})(?![\w./-])"
)


def _prefix_currency(prefix: re.Match[str]) -> str | None:
    if code := prefix["code"]:
        return "IDR" if code.lower().rstrip(".") == "rp" else code.upper()
    return _UNAMBIGUOUS_SYMBOLS.get(prefix[0].strip())


def _amount(text: str, currency: str | None) -> Decimal | None:
    value = " ".join(text.split())
    if prefix := _CURRENCY_PREFIX.match(value):
        if code := _prefix_currency(prefix):
            if code not in _CURRENCIES or (currency is not None and code != currency):
                return None
            currency = code
        value = value[prefix.end():]
    negative = value.startswith("-")
    if negative:
        value = value[1:]
    fraction = ""
    if match := re.fullmatch(r"(.+)([,.])([0-9]+)", value):
        value, mark, digits = match.groups()
        exponent = _CURRENCIES.get(currency) if currency else None
        groups = _INTEGER.fullmatch(match[0])
        if mark not in value and len(digits) <= (2 if exponent is None else exponent):
            fraction = "." + digits
        elif groups is None or (exponent is None and mark not in value and value.isdecimal()):
            return None
        else:
            value = match[0]
    if not _INTEGER.fullmatch(value):
        return None
    return Decimal(("-" if negative else "") + re.sub(r"[., ]", "", value) + fraction)


def _totals_and_currency(lines: list[str]) -> tuple[tuple[Decimal, ...], str | None]:
    """Every different printed total, and the currency if exactly one is printed."""
    currencies = {
        match[1].upper() for line in lines
        if (match := _CURRENCY_LINE.fullmatch(line)) and match[1].upper() in _CURRENCIES
    }
    if len(currencies) > 1:
        return (), None
    currency = next(iter(currencies), None)
    candidates = set()
    for index, line in enumerate(lines):
        match = _TOTAL_LINE.fullmatch(line)
        if match is None:
            continue
        text = match["value"]
        if not text and index + 1 < len(lines):
            text = lines[index + 1]
        amount = _amount(text, currency)
        if prefix := _CURRENCY_PREFIX.match(" ".join(text.split())):
            if (code := _prefix_currency(prefix)) is not None and code in _CURRENCIES:
                currencies.add(code)
        if amount is not None:
            candidates.add(amount)
    totals = tuple(sorted(candidates))
    if len(currencies) > 1:
        return (totals if len(totals) > 1 else ()), None
    return totals, next(iter(currencies), None)


def _date_candidates(text: str) -> set[date]:
    candidates: set[date] = set()
    for match in _DATE.finditer(text):
        first, second, third = match["first"], match["second"], match["third"]
        a, b, c = int(first), int(second), int(third)
        if len(first) == 4 and len(third) != 4:
            readings = ((a, b, c),)
        elif len(third) == 4 and len(first) != 4:
            readings = ((c, b, a), (c, a, b))
        else:
            continue
        for year, month, day in readings:
            try:
                candidates.add(date(year, month, day))
            except ValueError:
                continue
    return candidates


def _date(lines: list[str]) -> date | None:
    labeled: set[date] = set()
    generic: set[date] = set()
    for line in lines:
        if _TRANSACTION_DATE.match(line):
            labeled.update(_date_candidates(_OTHER_DATE.split(line, maxsplit=1)[0]))
        elif not _OTHER_DATE.search(line):
            generic.update(_date_candidates(line))
    candidates = labeled or generic
    return next(iter(candidates)) if len(candidates) == 1 else None


def parse_ocr_text(text: str) -> SecondReading:
    lines = [line for line in text.splitlines() if line.strip()]
    totals, currency = _totals_and_currency(lines)
    return SecondReading(
        total=totals[0] if len(totals) == 1 else None, date=_date(lines), currency=currency,
        conflicting_totals=totals if len(totals) > 1 else (),
    )


class TesseractReader:
    def __init__(self, executable: str = "tesseract", *, language: str = "eng", timeout: float = 15.0) -> None:
        self.executable = executable
        self.language = language
        self.timeout = timeout

    def read(self, image: bytes) -> SecondReading:
        try:
            result = subprocess.run(
                [self.executable, "stdin", "stdout", "-l", self.language, "--psm", "6"],
                input=image, capture_output=True, check=True, timeout=self.timeout,
            )
        except (OSError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as error:
            error_name = type(error).__name__
            _LOGGER.warning("Tesseract failed (%s)", error_name)
            return SecondReading(ocr_error=error_name)
        return parse_ocr_text(result.stdout.decode("utf-8", errors="replace"))
