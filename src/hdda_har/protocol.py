from __future__ import annotations

import numpy as np

RAW_IDS = [1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 16, 17, 18, 19, 20, 24]
NAMES = ["lying", "sitting", "standing", "walking", "running", "cycling", "Nordic walking",
         "watching TV", "computer work", "car driving", "ascending stairs", "descending stairs",
         "vacuum cleaning", "ironing", "folding laundry", "house cleaning", "playing soccer", "rope jumping"]
OPTIONAL_PERSON = {110: 101, 111: 105, 112: 106, 113: 108, 114: 109}
PUBLISHED_NAMES = [["watching TV", "house cleaning", "standing", "ascending stairs"],
                   ["walking", "rope jumping", "sitting", "descending stairs"],
                   ["playing soccer", "lying", "vacuum cleaning", "computer work"],
                   ["cycling", "running", "Nordic walking"],
                   ["ironing", "car driving", "folding laundry"]]
PUBLISHED = [[NAMES.index(n) for n in f] for f in PUBLISHED_NAMES]


def make_plan(regroupings=10, seed=20261029):
    rng = np.random.default_rng(seed)
    groups = [{"name": "published", "folds": PUBLISHED}]
    for g in range(regroupings):
        order = rng.permutation(18)
        folds = [a.tolist() for a in np.split(order, [4, 8, 12, 15])]
        groups.append({"name": f"random_{g:02d}", "folds": folds})
    return groups


def inner_folds(classes, seed):
    """Three fixed pseudo-unseen groups; no outer test class can enter."""
    classes = np.array(sorted(classes), dtype=int)
    rng = np.random.default_rng(seed)
    return [a.tolist() for a in np.array_split(rng.permutation(classes), 3)]
