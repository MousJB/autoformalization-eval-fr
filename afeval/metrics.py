from __future__ import annotations

from math import comb


def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator (Chen et al., 2021): n samples, c of them correct."""
    if k > n:
        raise ValueError("k cannot be larger than n")
    if n - c < k:
        return 1.0
    return 1.0 - comb(n - c, k) / comb(n, k)
