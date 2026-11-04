"""Archive existing result records without changing or completing an experiment.

The ZIP contains results/... paths, so extracting into the project restores them.
An active run can create additional records after enumeration; those are not part
of this snapshot. Locks and temporary atomic-write files are never archived.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path, default=ROOT / "artifacts/results_snapshot.zip")
    ap.add_argument("--require-complete", action="store_true", help="require matching complete summary and passed audit")
    a = ap.parse_args()
    if a.output.exists():
        raise SystemExit("Snapshot exists. Choose a new --output to preserve the previous snapshot.")
    started = datetime.now(timezone.utc).isoformat()
    completion = None
    if a.require_complete:
        full = ROOT / "results/full"
        summary = json.loads((full / "summary.json").read_text(encoding="utf-8"))
        audit = json.loads((full / "AUDIT.json").read_text(encoding="utf-8"))
        run = json.loads((full / "run.json").read_text(encoding="utf-8"))
        if not summary["full_study_complete"] or audit["audit_status"] != "passed" or audit["run_id"] != run["run_id"]:
            raise SystemExit("Final snapshot requires a complete summary and matching passed audit")
        completion = {"run_id": run["run_id"], "full_study_complete": True, "audit_status": "passed",
                      "summary_sha256": hashlib.sha256((full / "summary.json").read_bytes()).hexdigest(),
                      "audit_sha256": hashlib.sha256((full / "AUDIT.json").read_bytes()).hexdigest()}
    files = sorted(p for p in (ROOT / "results").rglob("*") if p.is_file() and p.name != ".run.lock" and not p.name.endswith(".tmp"))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    records = []
    counts = {}
    with ThreadPoolExecutor(max_workers=16) as readers, zipfile.ZipFile(a.output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for p, raw in zip(files, readers.map(Path.read_bytes, files)):
            name = p.relative_to(ROOT).as_posix()
            archive.writestr(name, raw)
            key = "/".join(p.relative_to(ROOT / "results").parts[:2])
            counts[key] = counts.get(key, 0)+1
            records.append({"path": name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
            if len(records) % 10000 == 0:
                print(f"Archived {len(records)}/{len(files)} result records", flush=True)
    # A separate member manifest avoids pretending this archive is a final result.
    manifest_path = a.output.with_suffix(".manifest.json")
    manifest = {"started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
                "status": "completed_run_snapshot_with_passed_audit" if completion else "snapshot_only_not_a_completion_claim", "archive": a.output.name,
                "completion": completion,
                "archive_sha256": hashlib.sha256(a.output.read_bytes()).hexdigest(),
                "file_count": len(records), "counts": counts, "files": records}
    manifest_path.write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    with zipfile.ZipFile(a.output) as archive:
        bad = archive.testzip()
        if bad:
            raise RuntimeError(f"Archive CRC verification failed for {bad}")
        if len(archive.infolist()) != len(records):
            raise RuntimeError("Snapshot member count mismatch")
    print(json.dumps({"archive": str(a.output), "bytes": a.output.stat().st_size, "file_count": len(records), "counts": counts, "crc_verified": True}))


if __name__ == "__main__":
    main()
