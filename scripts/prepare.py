"""Prepare local data and frozen vectors. Run from any working directory."""
from __future__ import annotations

import argparse
import pickle
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np
from hdda_har.features import prepare
from hdda_har.io import digest, read_json, unit, write_json
from hdda_har.protocol import NAMES, OPTIONAL_PERSON, make_plan


def copy_verified(source, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    expected = digest(source)
    if dest.exists():
        if digest(dest) != expected:
            raise RuntimeError(f"Refusing to replace different local file: {dest}")
    else:
        shutil.copy2(source, dest)
    if digest(dest) != expected:
        raise IOError(f"Copy hash mismatch: {dest}")
    return {"source": str(source), "destination": str(dest.relative_to(ROOT)), "sha256": expected, "bytes": dest.stat().st_size}


def import_existing(repo):
    repo = Path(repo).resolve()
    records = []
    for s in range(101, 115):
        p = repo / f"data/imu/pamap2/subject{s}.dat"
        if not p.is_file():
            raise FileNotFoundError(p)
    for s in range(101, 115):
        records.append(copy_verified(repo / f"data/imu/pamap2/subject{s}.dat", ROOT / f"data/raw/pamap2/subject{s}.dat"))
    feats = repo / "data/feats"
    # Only read this trusted, explicitly supplied local repository pickle. Outputs use safe NPZ.
    t = np.load(feats / "pamap2_pe_text.npz", allow_pickle=False)
    text = np.stack([t["emb"][t["labels"].tolist().index(n)] for n in NAMES])
    with open(feats / "pamap2_pe_video_feat.pkl", "rb") as f:
        video = pickle.load(f)
    clip_counts = [len(video[n]) for n in NAMES]
    vm = np.stack([unit(np.stack([np.asarray(a[1]) for a in video[n]])).mean(0) for n in NAMES])
    for name, emb in [("pe_text", unit(text)), ("pe_video", unit(vm))]:
        dest = ROOT / f"data/vectors/{name}.npz"
        if dest.exists():
            old = np.load(dest, allow_pickle=False)
            if old["labels"].tolist() != NAMES or not np.allclose(old["emb"], emb, atol=0, rtol=0):
                raise RuntimeError(f"Refusing to replace different {dest}")
        else:
            np.savez_compressed(dest, labels=np.array(NAMES), emb=emb)
    for p in [feats / "pamap2_pe_text.npz", feats / "pamap2_pe_video_feat.pkl"]:
        records.append({"source": str(p), "sha256": digest(p), "bytes": p.stat().st_size})
    commit = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    status = subprocess.run(["git", "-C", str(repo), "status", "--short"], capture_output=True, text=True, check=True).stdout
    write_json(ROOT / "data/import_manifest.json", {"repo": str(repo), "commit": commit, "working_tree_status": status,
               "files": records, "clip_counts": dict(zip(NAMES, clip_counts)),
               "pe_text_template": "a video of a person {activity.lower()}.",
               "video_aggregation": "L2-normalize each clip; arithmetic mean per activity; L2-normalize class mean; no PE text mixing",
               "encoder_metadata": "PE-Core L/14 according to source zshar/vectors.py; original extraction revision not recorded"})
    audit_dir = ROOT / "docs/source_snapshot"
    for rel in ["zshar/config.py", "zshar/data.py", "zshar/vectors.py", "zshar/readers/sezharn_data.py", "zshar/readers/LICENSE_SEZ-HARN", "scripts/setup_data.py"]:
        copy_verified(repo / rel, audit_dir / rel)
    print("Imported raw files and separate PE text/video vectors; hashes verified")


def download():
    url = "https://archive.ics.uci.edu/static/public/231/pamap2+physical+activity+monitoring.zip"
    out = ROOT / "data/raw/pamap2"
    if all((out / f"subject{s}.dat").exists() for s in range(101, 115)):
        print("All 14 raw files already present")
        return
    archive = ROOT / "data/downloads/pamap2.zip"
    archive.parent.mkdir(parents=True, exist_ok=True)
    if not archive.exists():
        print("Downloading UCI PAMAP2 archive (~650 MB)", flush=True)
        temp = archive.with_suffix(".part")
        with urllib.request.urlopen(url, timeout=120) as src, temp.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        temp.replace(archive)
    # Extract only desired file members; never trust archive paths for filesystem destinations.
    def unpack(path):
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                p = Path(name)
                if p.suffix.lower() == ".zip":
                    nested = archive.parent / "PAMAP2_Dataset.zip"
                    with z.open(name) as src, nested.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
                    unpack(nested)
                if p.suffix != ".dat" or not p.stem.startswith("subject"):
                    continue
                subject = int(p.stem[7:])
                if "Protocol" in p.parts and subject in range(101, 110):
                    target = subject
                elif "Optional" in p.parts and subject in OPTIONAL_PERSON.values():
                    target = {v: k for k, v in OPTIONAL_PERSON.items()}[subject]
                else:
                    continue
                out.mkdir(parents=True, exist_ok=True)
                dest = out / f"subject{target}.dat"
                if not dest.exists():
                    with z.open(name) as src, dest.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
    unpack(archive)
    if not all((out / f"subject{s}.dat").exists() for s in range(101, 115)):
        raise RuntimeError("Download did not contain all 14 files")
    write_json(ROOT / "data/download_manifest.json", {"url": url, "archive_sha256": digest(archive),
               "files": {p.name: digest(p) for p in sorted(out.glob("*.dat"))}})


def mpnet(revision=None):
    dest = ROOT / "data/vectors/mpnet_text.npz"
    meta = dest.with_suffix(".json")
    if dest.exists() and meta.exists():
        m = read_json(meta)
        if m["sha256"] != digest(dest):
            raise RuntimeError("MPNet output hash mismatch")
        print("MPNet vectors already prepared and verified")
        return
    import os
    os.environ["HF_HOME"] = str(ROOT / "data/models/hf_home")
    os.environ["HF_HUB_CACHE"] = str(ROOT / "data/models")
    os.environ["SENTENCE_TRANSFORMERS_HOME"] = str(ROOT / "data/models")
    from huggingface_hub import HfApi
    from sentence_transformers import SentenceTransformer
    model_id = "sentence-transformers/all-mpnet-base-v2"
    revision = revision or HfApi().model_info(model_id).sha
    prompts = [f"a person {n.lower()}" for n in NAMES]
    model = SentenceTransformer(model_id, revision=revision, device="cpu", cache_folder=str(ROOT / "data/models"))
    emb = model.encode(prompts, batch_size=18, convert_to_numpy=True, normalize_embeddings=True, show_progress_bar=True)
    if emb.shape != (18, 768) or not np.isfinite(emb).all():
        raise ValueError("MPNet shape/finite check failed")
    np.savez_compressed(dest, labels=np.array(NAMES), emb=emb)
    import importlib.metadata
    write_json(meta, {"model": model_id, "revision": revision, "prompts": prompts, "sha256": digest(dest),
                      "sentence_transformers_version": importlib.metadata.version("sentence-transformers"),
                      "note": "Frozen encoder inference only; no fitting or neural training"})
    print("Saved 18 frozen MPNet vectors")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("import"); p.add_argument("--source", type=Path, default=Path(r"E:\vs\HAR-ZeroShot-ResMiniNet"))
    sub.add_parser("download")
    p = sub.add_parser("mpnet"); p.add_argument("--revision")
    p = sub.add_parser("features"); p.add_argument("--config", type=Path, default=ROOT / "configs/study.json")
    p.add_argument("--raw", type=Path, default=ROOT / "data/raw/pamap2"); p.add_argument("--output", type=Path, default=ROOT / "data/features")
    sub.add_parser("plan")
    a = ap.parse_args()
    if a.command == "import": import_existing(a.source)
    elif a.command == "download": download()
    elif a.command == "mpnet": mpnet(a.revision)
    elif a.command == "features": prepare(a.raw, a.output, read_json(a.config)["features"])
    elif a.command == "plan":
        cfg = read_json(ROOT / "configs/study.json")
        write_json(ROOT / "configs/folds.json", make_plan(cfg["regroupings"], cfg["seed"]))
        print("Saved published + 10 random class partitions")


if __name__ == "__main__":
    main()
