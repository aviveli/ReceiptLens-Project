import subprocess
import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import patch

from services.ai.ocr import TesseractReader, parse_ocr_text


class OCRTests(unittest.TestCase):
    def test_uses_final_amount_not_subtotal_cash_or_change(self):
        reading = parse_ocr_text(
            "2026-12-26 15:19\nSubtotal Rp 80.000\nTotal Tax 8.000\n"
            "Grand Total: Rp 88.000\nCash Rp 100.000\nChange Rp 12.000"
        )
        self.assertEqual(reading.total, Decimal("88000"))
        self.assertEqual(reading.date, date(2026, 12, 26))
        self.assertEqual(reading.currency, "IDR")

    def test_handles_split_total_and_unambiguous_numeric_date(self):
        reading = parse_ocr_text("Date: 26/12/2026\nAmount Due:\nUSD 1,234.50\nCash 2000")
        self.assertEqual(reading.total, Decimal("1234.50"))
        self.assertEqual(reading.date, date(2026, 12, 26))
        self.assertEqual(reading.currency, "USD")

    def test_does_not_guess_a_total_or_date_when_candidates_conflict(self):
        reading = parse_ocr_text("Date: 04/05/2026\nTotal: 88000\nTotal: 89000\n")
        self.assertIsNone(reading.total)
        self.assertEqual(reading.conflicting_totals, (Decimal("88000"), Decimal("89000")))
        self.assertIsNone(reading.date)
        not_found = parse_ocr_text("2026-02-30\nSubtotal 88000\nTotal Cash 89000\n")
        self.assertIsNone(not_found.total)
        self.assertEqual(not_found.conflicting_totals, ())
        repeated = parse_ocr_text("Total: 88000\nGrand Total: 88000")
        self.assertEqual((repeated.total, repeated.conflicting_totals), (Decimal("88000"), ()))
        self.assertIsNone(not_found.date)
        self.assertIsNone(parse_ocr_text("Total: 88000\nTotal Amount: 89000").total)

    def test_reads_attached_currency_codes_and_currency_specific_precision(self):
        for text, total, currency in (
            ("Total: IDR85.000", "85000", "IDR"),
            ("Total: USD1,234.50", "1234.50", "USD"),
            ("Currency: KWD\nTotal: 1.234", "1.234", "KWD"),
        ):
            with self.subTest(text=text):
                reading = parse_ocr_text(text)
                self.assertEqual(reading.total, Decimal(total))
                self.assertEqual(reading.currency, currency)
        self.assertIsNone(parse_ocr_text("Total: 1.234").total)

    def test_reports_currency_only_for_unambiguous_printed_markers(self):
        self.assertEqual(parse_ocr_text("Total: \u20ac12.34").currency, "EUR")
        for text in ("Total: $12.34", "Subtotal: USD 10.00\nTotal: 12.34", "Currency: IDR\nTotal: USD 12.34"):
            with self.subTest(text=text):
                self.assertIsNone(parse_ocr_text(text).currency)

    def test_expiration_date_is_not_a_transaction_date(self):
        expiration = "Coupon expires: 2027-01-31"
        self.assertIsNone(parse_ocr_text(expiration).date)
        text = f"Transaction date: 2026-12-26\n{expiration}"
        self.assertEqual(parse_ocr_text(text).date, date(2026, 12, 26))
        self.assertIsNone(parse_ocr_text("Date: 2026-12-26\nReceipt date: 2026-12-27").date)

    @patch("services.ai.ocr.subprocess.run")
    def test_tesseract_reads_image_bytes_and_surfaces_errors_separately(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, stdout=b"Total Rp 88.000")
        self.assertEqual(TesseractReader().read(b"receipt").total, Decimal("88000"))
        self.assertEqual(run.call_args.args[0][:3], ["tesseract", "stdin", "stdout"])
        self.assertEqual(run.call_args.kwargs["input"], b"receipt")

        run.side_effect = subprocess.TimeoutExpired("tesseract", 15)
        with self.assertLogs("services.ai.ocr", level="WARNING"):
            result = TesseractReader().read(b"receipt")
        self.assertIsNone(result.total)
        self.assertIsNone(result.date)
        self.assertEqual(result.ocr_error, "TimeoutExpired")
