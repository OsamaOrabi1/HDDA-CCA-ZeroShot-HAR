from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from .io import digest, identity, write_json
from .protocol import NAMES, OPTIONAL_PERSON, RAW_IDS

STATS = ["mean", "std", "min", "max", "median", "iqr", "skew", "kurtosis_excess", "energy",
         "mean_crossing_rate", "dominant_hz", "band_0_0.5", "band_0.5_3", "band_3_10", "band_10_50"]
TRIADS = [f"{s}_{m}" for s in ["hand", "chest", "ankle"] for m in ["acc16", "gyro"]]
SIGNALS = [f"{t}_{a}" for t in TRIADS for a in "xyz"] + [f"{t}_magnitude" for t in TRIADS]
FEATURE_NAMES = [f"{s}__{t}" for s in SIGNALS for t in STATS] + [f"{s}__corr_{a}" for s in TRIADS for a in ["xy", "xz", "yz"]]
# Zero-based columns of the ORIGINAL 54-column UCI files, not of s[3:].
COLUMNS = [i for base in [3, 20, 37] for i in [base+1, base+2, base+3, base+7, base+8, base+9]]


def extract_window(window, cfg):
    x = np.asarray(window, dtype=np.float64)
    if x.shape != (cfg["window_samples"], 18) or not np.isfinite(x).all():
        raise ValueError(f"Invalid raw window {x.shape}")
    triads = x.reshape(len(x), 6, 3)
    s = np.column_stack([x, np.linalg.norm(triads, axis=2)])
    mean = s.mean(0)
    z = s - mean
    var = np.mean(z*z, axis=0)
    sd = np.sqrt(var)
    safe = np.maximum(sd, 1e-15)
    skew = np.mean((z / safe)**3, axis=0)
    kurt = np.mean((z / safe)**4, axis=0) - 3
    skew[sd < 1e-15] = 0
    kurt[sd < 1e-15] = 0
    # One-sided rectangular-window periodogram: band sums have units signal^2.
    ps = np.abs(np.fft.rfft(z, axis=0))**2 / len(s)**2
    ps[1:] *= 2
    if len(s) % 2 == 0:
        ps[-1] /= 2
    freq = np.fft.rfftfreq(len(s), 1 / cfg["sampling_hz"])
    dom = freq[1 + ps[1:].argmax(0)]
    dom[sd < 1e-15] = 0
    bands = [ps[(freq >= lo) & (freq < hi)].sum(0) for lo, hi in cfg["bands_hz"]]
    values = [mean, sd, s.min(0), s.max(0), np.median(s, 0), np.quantile(s, .75, axis=0)-np.quantile(s, .25, axis=0),
              skew, kurt, np.mean(s*s, axis=0), np.mean((z[1:] > 0) != (z[:-1] > 0), axis=0), dom, *bands]
    corr = []
    for t in triads.transpose(1, 0, 2):
        tc = t - t.mean(0)
        for a, b in [(0, 1), (0, 2), (1, 2)]:
            den = np.linalg.norm(tc[:, a])*np.linalg.norm(tc[:, b])
            corr.append(float(tc[:, a] @ tc[:, b] / den) if den > 1e-15 else 0.0)
    out = np.r_[np.stack(values, axis=1).ravel(), corr]
    if out.shape != (378,) or not np.isfinite(out).all():
        raise ValueError("Nonfinite feature vector")
    return out


def starts(length, cfg):
    n, stride = cfg["window_samples"], cfg["stride_samples"]
    if cfg["legacy_drop_last"]:
        return np.arange(0, max(0, length-n), stride, dtype=int)[:-1]
    return np.arange(0, max(0, length-n+1), stride, dtype=int)


def segments(raw, cfg):
    """Break on labels, label 0, and timestamp gaps. Optional legacy mode skips label 0."""
    labels = raw[:, 1].astype(int)
    if cfg["segmentation"] == "legacy_v2":
        rows = np.flatnonzero(labels != 0)
        cuts = np.r_[0, 1+np.flatnonzero(np.diff(labels[rows]) != 0), len(rows)]
        for a, b in zip(cuts[:-1], cuts[1:]):
            if b > a:
                yield rows[a:b]
    else:
        gap = np.diff(raw[:, 0])
        cuts = np.r_[0, 1+np.flatnonzero((np.diff(labels) != 0) | (gap > 1.5/cfg["sampling_hz"]) | (gap <= 0)), len(raw)]
        for a, b in zip(cuts[:-1], cuts[1:]):
            if labels[a] != 0:
                yield np.arange(a, b)


def interpolate(x):
    x = x.copy()
    for j in range(x.shape[1]):
        ok = np.isfinite(x[:, j])
        if not ok.any():
            return None
        x[:, j] = np.interp(np.arange(len(x)), np.flatnonzero(ok), x[ok, j])
    return x


def prepare(raw_dir, out_dir, cfg):
    raw_dir, out_dir = Path(raw_dir), Path(out_dir)
    files = [raw_dir / f"subject{s}.dat" for s in range(101, 115)]
    if not all(f.is_file() for f in files):
        raise FileNotFoundError("Need all 14 PAMAP2 Protocol+Optional files; run import or download first")
    out_dir.mkdir(parents=True, exist_ok=True)
    provenance = {"settings": cfg, "files": [{"file": p.name, "sha256": digest(p), "bytes": p.stat().st_size} for p in files],
                  "implementation_sha256": digest(Path(__file__)), "feature_names": FEATURE_NAMES}
    dest = out_dir / "pamap2_features.npz"
    manifest = out_dir / "manifest.json"
    from .io import read_json
    if dest.exists() and manifest.exists():
        old = read_json(manifest)
        if old.get("input_id") == identity(provenance) and old.get("features_sha256") == digest(dest):
            print("Features already prepared and verified", flush=True)
            return dest
        raise RuntimeError("Feature cache differs. Choose another output directory; do not mix protocols")
    X, y, person, rows, audit = [], [], [], [], []
    for path in files:
        print(f"Extracting {path.name}", flush=True)
        raw = np.loadtxt(path, dtype=float, usecols=[0, 1, *COLUMNS])
        subject = int(path.stem[7:])
        subject = OPTIONAL_PERSON.get(subject, subject)
        used, discarded = 0, 0
        for sid, idx in enumerate(segments(raw, cfg)):
            label = int(raw[idx[0], 1])
            if label not in RAW_IDS:
                raise ValueError(f"Unexpected activity {label}")
            signal = interpolate(raw[idx, 2:])
            if signal is None:
                discarded += 1
                continue
            for start in starts(len(signal), cfg):
                X.append(extract_window(signal[start:start+cfg["window_samples"]], cfg))
                y.append(RAW_IDS.index(label)); person.append(subject)
                rows.append([len(y)-1, path.name, sid, int(idx[start]), float(raw[idx[start], 0]), subject, label])
                used += 1
        audit.append({"file": path.name, "windows": used, "segments_with_empty_channel": discarded})
    if set(y) != set(range(18)):
        raise ValueError("Not all 18 activities have windows")
    X = np.asarray(X)
    np.savez_compressed(dest, X=X, y=np.array(y), person=np.array(person), feature_names=np.array(FEATURE_NAMES), class_names=np.array(NAMES))
    with open(out_dir / "windows.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["window", "file", "segment", "raw_start_row", "timestamp", "person", "raw_activity"]); w.writerows(rows)
    write_json(manifest, {**provenance, "input_id": identity(provenance), "features_sha256": digest(dest),
                          "shape": X.shape, "class_counts": np.bincount(y, minlength=18), "persons": sorted(set(person)), "audit": audit})
    print(f"Prepared {len(X)} windows x 378 features", flush=True)
    return dest
