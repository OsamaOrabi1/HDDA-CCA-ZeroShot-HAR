from __future__ import annotations

import numpy as np
from scipy.stats import wilcoxon


def permutation_p(observed, null):
    null = np.asarray(null)
    return float((1 + np.sum(null >= observed - 1e-12)) / (len(null) + 1))


def signed_rank(differences, alternative="two-sided"):
    d = np.asarray(differences, dtype=float)
    if np.all(np.abs(d) < 1e-12):
        return 1.0
    # Exact only in the absence of zeros/ties; otherwise scipy handles them.
    return float(wilcoxon(d, alternative=alternative, method="auto").pvalue)


def holm(pvalues):
    p = np.asarray(pvalues, dtype=float)
    order = np.argsort(p)
    adjusted = np.minimum(1, np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1)))
    out = np.empty_like(p); out[order] = adjusted
    return out.tolist()
