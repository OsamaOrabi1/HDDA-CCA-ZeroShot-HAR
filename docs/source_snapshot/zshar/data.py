"""IMU data: dataset readers, windows per participant, and a small torch dataset."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import Dataset

from .config import DATA_FILES, L, OVERLAP, PAMAP2_OPTIONAL, WINDOW


def imu_path(data_root: str | Path, ds: str) -> str:
    return str(Path(data_root) / DATA_FILES[ds])


def load_reader(ds: str, data_root: str | Path, model: str):
    """SEZ-HARN reader for the dataset. Our encoder gets each window resampled to L points; the BiLSTM keeps the reader's
    own 'squeeze' (mean and std of 20-sample slices)."""
    from .readers.sezharn_data import DaLiAcReaderV2, MHEALTHReaderV2, PAMAP2ReaderV2
    reader = {"pamap2": PAMAP2ReaderV2, "daliac": DaLiAcReaderV2, "mhealth": MHEALTHReaderV2}[ds](imu_path(data_root, ds))
    if model.startswith("ours"):
        reader.aggregate = lambda w, width: np.stack(
            [np.interp(np.linspace(0, len(w) - 1, L), np.arange(len(w)), w[:, j].astype(np.float64)) for j in range(w.shape[1])], 1)
    return reader


def segments(reader, ds: str, data_root: str | Path):
    """[(segment array, class id, participant)] using the reader's own segmentation, per participant."""
    path = imu_path(data_root, ds)
    to_id = {raw: i for i, (raw, _) in enumerate(reader.label_map)}
    out = []
    if ds == "pamap2":
        for f in sorted(os.listdir(path)):
            subj = int(f[7:10]); subj = PAMAP2_OPTIONAL.get(subj, subj)
            d = reader.readFile(os.path.join(path, f), reader.cols)
            out += [(d["data"][k], to_id[d["target"][k]], subj) for k in d["data"]]
    elif ds == "daliac":
        for i in range(1, 20):
            d = reader.readFile(os.path.join(path, f"dataset_{i}.txt"))
            out += [(d["data"][k], to_id[d["target"][k]], i) for k in d["data"]]
    else:
        for subj, g in reader.df.groupby("subject"):
            data, labels, _ = reader.readMHFiles(g.reset_index(drop=True))
            out += [(s, to_id[int(l)], int(str(subj).replace("subject", ""))) for s, l in zip(data, labels)]
    return out


def windows(reader, ds: str, data_root: str | Path):
    """All windows with class and participant: X (N, T, C), y (N,), person (N,)."""
    X, y, p = [], [], []
    for s, c, subj in segments(reader, ds, data_root):
        for w in reader.windowing(np.asarray(s), WINDOW, OVERLAP[ds]):
            X.append(reader.aggregate(w, 20)); y.append(c); p.append(subj)
    return np.nan_to_num(np.asarray(X, dtype=np.float32)), np.array(y), np.array(p)


class WinDS(Dataset):
    """Windows with labels re-indexed to positions in `classes`."""

    def __init__(self, X, y, classes):
        self.X = torch.from_numpy(np.asarray(X, dtype=np.float32))
        self.y = torch.tensor([list(classes).index(c) for c in y])

    def __len__(self):
        return len(self.y)

    def __getitem__(self, i):
        return self.X[i], self.y[i]
