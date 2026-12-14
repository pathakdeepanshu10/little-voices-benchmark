"""Small, dependency-free statistics used by the scorers.

Every number the benchmark publishes carries a 95% interval, because cells
such as "Telugu, age 2-3" can be small, and a lucky model should not look
better than it is.
"""

from __future__ import annotations

import math
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TypeVar

T = TypeVar("T")

Z_95 = 1.959963984540054


@dataclass(frozen=True)
class Proportion:
    """k out of n, with a Wilson 95% interval."""

    k: int
    n: int

    @property
    def value(self) -> float:
        return self.k / self.n if self.n else math.nan

    @property
    def ci(self) -> tuple[float, float]:
        return wilson_interval(self.k, self.n)


def wilson_interval(successes: int, n: int, z: float = Z_95) -> tuple[float, float]:
    """Wilson score interval for a proportion. Behaves well for small n and for 0% or 100%."""
    if n == 0:
        return (math.nan, math.nan)
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def cohen_kappa(a: Sequence, b: Sequence) -> float:
    """Cohen's kappa: agreement between two raters beyond what chance would give.

    1 = perfect agreement, 0 = no better than chance, < 0 = worse than chance.
    Returns NaN when it is undefined (no items, or both raters always use one
    and the same category).
    """
    if len(a) != len(b):
        raise ValueError("raters must label the same items")
    n = len(a)
    if n == 0:
        return math.nan
    observed = sum(x == y for x, y in zip(a, b)) / n
    categories = set(a) | set(b)
    expected = sum((list(a).count(c) / n) * (list(b).count(c) / n) for c in categories)
    if expected == 1:
        return math.nan
    return (observed - expected) / (1 - expected)


def _percentile(sorted_values: Sequence[float], q: float) -> float:
    """Linear-interpolation percentile, q in [0, 1]."""
    if not sorted_values:
        return math.nan
    pos = q * (len(sorted_values) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def bootstrap_interval(
    items: Sequence[T],
    statistic: Callable[[Sequence[T]], float],
    n_resamples: int = 1000,
    seed: int = 0,
    level: float = 0.95,
) -> tuple[float, float]:
    """Percentile bootstrap interval, resampling clips with replacement.

    Fixed seed, so the published table is reproducible to the digit.
    """
    if not items:
        return (math.nan, math.nan)
    rng = random.Random(seed)
    n = len(items)
    values = []
    for _ in range(n_resamples):
        sample = [items[rng.randrange(n)] for _ in range(n)]
        v = statistic(sample)
        if not math.isnan(v):
            values.append(v)
    values.sort()
    tail = (1 - level) / 2
    return (_percentile(values, tail), _percentile(values, 1 - tail))
