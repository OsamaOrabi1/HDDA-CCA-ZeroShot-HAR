"""Run resumable stages of the HDDA study; default settings are the frozen plan."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from threadpoolctl import threadpool_limits
from hdda_har.experiment import bind_run, ceiling, h1, load_data, null_transfer, summarize, transfer
from hdda_har.io import read_json, write_json


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=["check", "h1", "transfer", "null", "lopo", "ceiling", "report", "all", "benchmark"])
    ap.add_argument("--config", type=Path, default=ROOT / "configs/study.json")
    ap.add_argument("--features", type=Path, default=ROOT / "data/features/pamap2_features.npz")
    ap.add_argument("--vectors", type=Path, default=ROOT / "data/vectors")
    ap.add_argument("--output", type=Path, default=ROOT / "results/full")
    ap.add_argument("--sources", nargs="+", choices=["pe_text", "pe_video", "mpnet_text"])
    ap.add_argument("--start", type=int, default=0, help="first null/permutation index (inclusive)")
    ap.add_argument("--stop", type=int, help="last null/permutation index (exclusive)")
    ap.add_argument("--groups", nargs="+", help="published, random_00, ..., random_09")
    ap.add_argument("--limit-folds", type=int, help="diagnostic subset; report remains incomplete")
    ap.add_argument("--threads", type=int, default=1, help="BLAS threads; avoid oversubscription")
    a = ap.parse_args()
    cfg = read_json(a.config)
    sources = a.sources or cfg["sources"]
    feature_manifest = a.features.parent / "manifest.json"
    from hdda_har.io import digest
    if not feature_manifest.exists():
        ap.error("Feature manifest is missing; run prepare.py features first")
    fm = read_json(feature_manifest)
    if fm["settings"] != cfg["features"] or fm["features_sha256"] != digest(a.features):
        ap.error("Feature settings or bytes do not match their manifest/current configuration")
    if a.start < 0 or (a.stop is not None and a.stop <= a.start):
        ap.error("Require 0 <= start < stop")
    expected = {"published", *[f"random_{i:02d}" for i in range(cfg["regroupings"])]}
    if a.groups and not set(a.groups) <= expected:
        ap.error("Unknown group name")
    mode = "benchmark" if a.stage == "benchmark" else "study"
    if mode == "benchmark" and a.output == ROOT / "results/full":
        a.output = ROOT / "results/benchmark"
    if a.stage == "check":
        X, y, person, V = load_data(a.features, a.vectors, sources)
        import numpy as np
        status = {"shape": X.shape, "counts": np.bincount(y, minlength=18), "persons": np.unique(person),
                  "sources": {s: v.shape for s, v in V.items()}, "config": str(a.config), "no_test_fits_run": True}
        write_json(ROOT / "validation/preflight.json", status)
        print(f"Preflight passed: {X.shape}, {len(V)} vector sources, {len(np.unique(person))} participants")
        return
    # An OS file lock is released even after a crash. Distinct outputs can run concurrently.
    a.output.mkdir(parents=True, exist_ok=True)
    lock = open(a.output / ".run.lock", "a+b")
    import os
    if lock.seek(0, 2) == 0:
        lock.write(b"0"); lock.flush()
    lock.seek(0)
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as e:
        raise SystemExit(f"Another process owns this output directory: {a.output}") from e
    try:
        with threadpool_limits(limits=a.threads):
            bind_run(a.output, cfg, a.features.resolve(), a.vectors.resolve(), sources, mode)
            X, y, person, V = load_data(a.features, a.vectors, sources)
            if a.stage == "benchmark":
                import time
                timing_path = a.output / "timing.json"
                if timing_path.exists():
                    print(read_json(timing_path))
                    print("Reused recorded benchmark timing. Choose a new --output to measure again.")
                    return
                tick = time.perf_counter()
                null_transfer(X, y, person, {sources[0]: V[sources[0]]}, cfg, a.output, 0, 1, ["random_00"], 1)
                elapsed = time.perf_counter()-tick
                prior = read_json(a.output / "null" / sources[0] / "random_00/fold_0/0000.json")["seconds"]
                elapsed = max(elapsed, prior)
                timing = {"seconds_one_fold_one_null_with_inner_selection": elapsed,
                          "rough_full_null_hours": elapsed * 50 * cfg["permutations"] * len(sources) / 3600,
                          "note": "Conservative cold-fold estimate; real runs reuse sensor bases across permutations. Benchmark sees real test outcomes; do not alter frozen plan after inspecting it."}
                write_json(a.output / "timing.json", timing)
                print(timing)
            if a.stage in ["h1", "all"]: h1(X, y, V, cfg, a.output, a.start, a.stop)
            if a.stage in ["transfer", "all"]: transfer(X, y, person, V, cfg, a.output, a.groups, limit_folds=a.limit_folds)
            if a.stage in ["null", "all"]: null_transfer(X, y, person, V, cfg, a.output, a.start, a.stop, a.groups, a.limit_folds)
            if a.stage in ["lopo", "all"]: transfer(X, y, person, V, cfg, a.output, lopo=True, limit_folds=a.limit_folds)
            if a.stage in ["ceiling", "all"]: ceiling(X, y, person, cfg, a.output)
            if a.stage in ["report", "all"]:
                s = summarize(a.output, cfg, sources)
                from hdda_har.plots import make_plots
                make_plots(a.output, X, y, V, cfg)
                print(f"Report status: {s['status']}; full study complete: {s['full_study_complete']}")
    finally:
        lock.close()


if __name__ == "__main__":
    main()
