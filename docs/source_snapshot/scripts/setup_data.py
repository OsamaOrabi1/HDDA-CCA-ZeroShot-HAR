"""Download the IMU datasets and the activity video clips into data/ (standard library only; resumes if interrupted).

  data/imu/mhealth/mhealth_raw_data.csv     MHEALTH as distributed with TEZARNet (github.com/nipdep/TEZARNet, Git LFS)
  data/imu/daliac/dataset_{1..19}.txt       DaLiAc as distributed with TEZARNet
  data/imu/pamap2/subject101-114.dat        PAMAP2 from the UCI repository: Protocol 101-109, Optional files of
                                            101/105/106/108/109 saved as 110-114 (the reader expects these names)
  data/videos/<dataset>/<activity>/*.mp4    417 clips (~10 per activity) from the TEZARNet authors' public Google Drive
                                            folder (ids in data/video_files.json)
  data/ckpt/tsn_r50_...pth                  only with --tsn: TSN-R50 Kinetics-400 checkpoint for the TSN baseline vectors

Usage: python scripts/setup_data.py [--only imu|videos] [--tsn]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEZ = "https://media.githubusercontent.com/media/nipdep/TEZARNet/main/data"
PAMAP2_ZIP = "https://archive.ics.uci.edu/static/public/231/pamap2+physical+activity+monitoring.zip"
DRIVE = "https://drive.usercontent.google.com/download?id={}&export=download&confirm=t"
OPTIONAL_AS = {101: 110, 105: 111, 106: 112, 108: 113, 109: 114}


def fetch(url, dst: Path, tries=4):
    if dst.exists() and dst.stat().st_size > 0:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "zshar-setup"}), timeout=120) as r, \
                    open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if tmp.stat().st_size < 1024 and b"<html" in tmp.read_bytes()[:200].lower():
                raise IOError("got an HTML page instead of the file (quota or permission)")
            tmp.rename(dst)
            return
        except Exception as e:   # noqa: BLE001
            print(f"  retry {k + 1}/{tries} {dst.name}: {e}", file=sys.stderr)
            time.sleep(3 * (k + 1))
    raise SystemExit(f"failed to download {url}")


def imu():
    print("MHEALTH, DaLiAc (TEZARNet repository) ...")
    fetch(f"{TEZ}/MHEALTH_Dataset/mhealth_raw_data.csv", DATA / "imu/mhealth/mhealth_raw_data.csv")
    for i in range(1, 20):
        fetch(f"{TEZ}/DaLiAc_Dataset/dataset_{i}.txt", DATA / f"imu/daliac/dataset_{i}.txt")
    out = DATA / "imu/pamap2"
    if len(list(out.glob("subject1*.dat"))) == 14:
        print("PAMAP2 already present")
        return
    print("PAMAP2 (UCI, ~650 MB) ...")
    zf = DATA / "downloads/pamap2.zip"
    fetch(PAMAP2_ZIP, zf)
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        zipfile.ZipFile(zf).extractall(td)
        for inner in list(td.rglob("*.zip")):           # the UCI archive wraps PAMAP2_Dataset.zip
            zipfile.ZipFile(inner).extractall(inner.parent)
        prot = next(p for p in td.rglob("Protocol") if p.is_dir())
        opt = next(p for p in td.rglob("Optional") if p.is_dir())
        out.mkdir(parents=True, exist_ok=True)
        for s in range(101, 110):
            shutil.copy(prot / f"subject{s}.dat", out / f"subject{s}.dat")
        for s, new in OPTIONAL_AS.items():
            shutil.copy(opt / f"subject{s}.dat", out / f"subject{new}.dat")
    print(f"  {len(list(out.glob('*.dat')))} PAMAP2 files")


def videos():
    files = json.loads((DATA / "video_files.json").read_text())
    print(f"{len(files)} video clips (Google Drive) ...")
    for i, v in enumerate(files, 1):
        fetch(DRIVE.format(v["id"]), DATA / "videos" / Path(*v["path"].replace("\\", "/").split("/")))
        if i % 50 == 0:
            print(f"  {i}/{len(files)}")


def tsn():
    from zshar.vectors import TSN_URL
    fetch(TSN_URL, DATA / "ckpt" / TSN_URL.rsplit("/", 1)[1])


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", choices=["imu", "videos"], default=None)
    ap.add_argument("--tsn", action="store_true", help="also download the TSN checkpoint (baseline vectors)")
    a = ap.parse_args()
    if a.only in (None, "imu"):
        imu()
    if a.only in (None, "videos"):
        videos()
    if a.tsn:
        tsn()
    print("done")
