"""Confidence intervals and three-way verdicts (pass / fail / inconclusive)."""

import math
import random
from collections.abc import Callable, Sequence
from typing import Literal

Z95 = 1.959963984540054
Verdict = Literal["pass", "fail", "inconclusive"]


def wilson(successes: int, n: int, z: float = Z95) -> tuple[float, float] | None:
    """Two-sided Wilson score interval; None when there is no denominator."""
    if n == 0:
        return None
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def percentile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated percentile, q in [0, 100]."""
    ordered = sorted(values)
    if not ordered:
        raise ValueError("percentile of an empty sequence")
    position = (len(ordered) - 1) * q / 100
    low, high = math.floor(position), math.ceil(position)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def bootstrap(
    values: Sequence[float], statistic: Callable[[Sequence[float]], float], *, resamples: int = 2000, seed: int = 0,
) -> tuple[float, float] | None:
    """Percentile bootstrap 95% CI with a fixed seed, so reruns give the same interval."""
    if not values:
        return None
    rng = random.Random(seed)
    estimates = sorted(statistic(rng.choices(values, k=len(values))) for _ in range(resamples))
    return percentile(estimates, 2.5), percentile(estimates, 97.5)


def paired_bootstrap_diff(
    a: Sequence[float], b: Sequence[float], *, resamples: int = 2000, seed: int = 0,
) -> tuple[float, float] | None:
    """95% CI of mean(b - a) over the same items."""
    if len(a) != len(b):
        raise ValueError("paired samples must have the same length")
    return bootstrap([y - x for x, y in zip(a, b)], lambda d: sum(d) / len(d), resamples=resamples, seed=seed)


def verdict(interval: tuple[float, float] | None, threshold: float, *, higher_is_better: bool) -> Verdict:
    """Pass if the whole CI is on the good side of the threshold, fail if it is wholly on the bad side."""
    if interval is None:
        return "inconclusive"
    low, high = interval
    if higher_is_better:
        return "pass" if low >= threshold else "fail" if high < threshold else "inconclusive"
    return "pass" if high <= threshold else "fail" if low > threshold else "inconclusive"
