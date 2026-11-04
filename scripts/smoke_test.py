"""Exercise every experiment stage on explicitly SYNTHETIC data, never real findings."""
from __future__ import annotations

import argparse
import copy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from threadpoolctl import threadpool_limits
from hdda_har.experiment import bind_run, ceiling, h1, load_data, null_transfer, summarize, transfer
from hdda_har.io import digest, read_json, unit, write_json
from hdda_har.linear import macro_accuracy
from hdda_har.plots import make_plots
from hdda_har.protocol import NAMES


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--output", type=Path, default=ROOT / "validation/synthetic_smoke")
    a = ap.parse_args()
    # Temporary input cache makes it impossible to confuse this with real feature preparation.
    with tempfile.TemporaryDirectory(prefix="synthetic_", dir=ROOT / "tmp") as td, threadpool_limits(1):
        td = Path(td)
        rng = np.random.default_rng(445)
        y = np.repeat(np.arange(18), 18)
        person = np.tile(np.repeat(np.arange(101, 110), 2), 18)
        semantic = rng.normal(size=(18, 12))
        X = semantic[y] @ rng.normal(size=(12, 378)) + rng.normal(size=(len(y), 378))*.5
        fp = td / "features.npz"
        np.savez_compressed(fp, X=X, y=y, person=person, class_names=np.array(NAMES))
        cfg = copy.deepcopy(read_json(ROOT / "configs/study.json"))
        cfg.update(regroupings=2, permutations=3)
        cfg["grid"] = dict(x_components=[8], y_components=[3,None], alpha_pairs=[[.1,.1]], rho_weighted=[False])
        cfg["ridge_alphas"] = [.1]
        for s in cfg["sources"]:
            emb = unit(semantic @ rng.normal(size=(12, 24)) + .1*rng.normal(size=(18, 24)))
            np.savez_compressed(td / f"{s}.npz", labels=np.array(NAMES), emb=emb)
        # Inputs live in a random temporary path; smoke output must be new on every invocation.
        if a.output.exists():
            raise SystemExit("Choose a new --output directory for another synthetic smoke run")
        bind_run(a.output, cfg, fp, td, cfg["sources"], "SYNTHETIC_TEST_ONLY")
        X, y, person, V = load_data(fp, td, cfg["sources"])
        h1(X, y, V, cfg, a.output)
        transfer(X, y, person, V, cfg, a.output)
        null_transfer(X, y, person, V, cfg, a.output)
        transfer(X, y, person, V, cfg, a.output, lopo=True)
        ceiling(X, y, person, cfg, a.output)
        s = summarize(a.output, cfg, cfg["sources"])
        assert s["full_study_complete"], "Smoke did not complete all stages"
        for path in (a.output / "observed").rglob("fold_*.json"):
            d = read_json(path)
            for method in ["cca","minimal","ridge"]:
                m = d[method]
                recomputed = macro_accuracy(y[m["test_indices"]], np.array(m["predictions"]), m["unseen"])
                assert abs(recomputed-m["accuracy"]) < 1e-12
        # Resumption is idempotent, with unchanged record bytes.
        hashes = {str(p): digest(p) for p in (a.output / "observed").rglob("*.json")}
        transfer(X, y, person, V, cfg, a.output)
        assert hashes == {str(p): digest(p) for p in (a.output / "observed").rglob("*.json")}
        changed = copy.deepcopy(cfg); changed["permutations"] += 1
        try:
            bind_run(a.output, changed, fp, td, cfg["sources"], "SYNTHETIC_TEST_ONLY")
        except RuntimeError:
            pass
        else:
            raise AssertionError("Changed configuration should fail resumption")
        make_plots(a.output, X, y, V, cfg)
        write_json(a.output / "TEST_ONLY.json", {"synthetic": True, "all_stages": "passed", "prediction_recomputation": "passed", "idempotent_resume": "passed", "config_mismatch_guard": "passed"})
        print("SYNTHETIC end-to-end verification passed. These are not PAMAP2 results.")


if __name__ == "__main__": main()
