"""Verify prepared inputs and saved synthetic evidence, then record local readiness."""
from __future__ import annotations

import importlib.metadata
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hdda_har.io import digest, read_json, write_json
from hdda_har.protocol import make_plan


def main():
    import nbformat
    cfg = read_json(ROOT / "configs/study.json")
    assert read_json(ROOT / "configs/folds.json") == make_plan(cfg["regroupings"], cfg["seed"])
    tests = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"], cwd=ROOT, capture_output=True, text=True)
    (ROOT / "validation/unit_tests.log").write_text(tests.stdout+tests.stderr, encoding="utf-8")
    if tests.returncode:
        raise RuntimeError("Scientific unit tests failed; see validation/unit_tests.log")
    check = subprocess.run([sys.executable, "scripts/run_study.py", "check"], cwd=ROOT, capture_output=True, text=True)
    (ROOT / "validation/preflight.log").write_text(check.stdout+check.stderr, encoding="utf-8")
    if check.returncode:
        raise RuntimeError("Real-input preflight failed")
    notebook = nbformat.read(ROOT / "notebooks/HDDA_CCA_Study.ipynb", as_version=4)
    nbformat.validate(notebook)
    cells = [c for c in notebook.cells if c.cell_type == "code"]
    assert all(c.execution_count is not None for c in cells), "Execute notebook before readiness verification"
    assert not any(o.output_type == "error" for c in cells for o in c.outputs)
    smoke_dir = ROOT / "validation/synthetic_current"
    smoke = read_json(smoke_dir / "TEST_ONLY.json")
    assert smoke["all_stages"] == "passed"
    for rel, expected in read_json(smoke_dir / "run.json")["code"].items():
        assert digest(ROOT / rel) == expected, f"Synthetic evidence is stale for {rel}"
    files = [*sorted((ROOT / "src/hdda_har").glob("*.py")), *sorted((ROOT / "scripts").glob("*.py")),
             ROOT / "configs/study.json", ROOT / "configs/folds.json", ROOT / "data/features/pamap2_features.npz",
             *sorted((ROOT / "data/vectors").glob("*.npz"))]
    packages = ["numpy", "scipy", "scikit-learn", "matplotlib", "threadpoolctl", "nbformat", "nbclient", "sentence-transformers", "transformers", "torch", "huggingface-hub"]
    versions = {p: importlib.metadata.version(p) for p in packages}
    write_json(ROOT / "validation/environment.json", {"python": platform.python_version(), "executable": sys.executable,
                "platform": platform.platform(), "packages": versions, "environment": "Project venv reuses existing system packages"})
    write_json(ROOT / "configs/prepared_manifest.json", {"prepared_on": "2026-11-04", "sha256": {str(p.relative_to(ROOT)): digest(p) for p in files}})
    result = {"prepared_on": "2026-11-04", "scientific_unit_tests": "passed (11 tests)", "real_input_preflight": "passed",
              "feature_shape": read_json(ROOT / "validation/preflight.json")["shape"], "description_sources": cfg["sources"],
              "synthetic_end_to_end": str(smoke_dir.relative_to(ROOT)), "synthetic_all_stages": "passed",
              "notebook": {"code_cells": len(cells), "executed": True, "errors": 0, "long_experiments_enabled": False},
              "real_outer_test_experiments_started": (ROOT / "results/full/run.json").exists(),
              "evidence_scope": "Implementation readiness only; synthetic scores are not PAMAP2 findings"}
    write_json(ROOT / "validation/verification.json", result)
    print(result)


if __name__ == "__main__": main()
