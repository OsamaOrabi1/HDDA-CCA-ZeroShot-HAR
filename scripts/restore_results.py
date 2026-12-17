"""Restore verified HDDA evidence from the Git archives, without replacing user files."""
import argparse
import hashlib
import tarfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVES = ROOT / "artifacts"
RUN = "defense_20261217_4d83e5b2"
CHECKSUMS = {
    "final_results_2026-11-05.zip": "c9a8a7e52d3a43ac41d60c45396770d675e481f7abc91f727d8047b7b8396296",
    f"{RUN}.tar.gz": "e62a58f3be663022f5f1095336b21bf926afb9965d8fdec07b7b3539136bf10e",
    "defense_inputs_20261217_4d83e5b2.tar.gz": "4d83e5b2925fa4ae531cb211d2a4b65993da565cd7e2adb9b29724e20adea301",
}


def save(root, relative, data):
    dest = root / relative
    if not dest.resolve().is_relative_to(root.resolve()) or dest.is_symlink():
        raise ValueError(f"Unsafe archive path: {relative}")
    if dest.exists():
        if dest.read_bytes() != data:
            raise FileExistsError(f"Different file already exists: {dest}. Use a clean checkout.")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true", help="Also restore the large November permutation trees")
    args = parser.parse_args()
    for name, expected in CHECKSUMS.items():
        if hashlib.sha256((ARCHIVES / name).read_bytes()).hexdigest() != expected:
            raise ValueError(f"Archive checksum mismatch: {name}")
    print("All three archive hashes match.")
    results = ROOT / "results"
    if not results.resolve().is_relative_to(ROOT):
        raise ValueError("The results directory points outside this repository")
    with zipfile.ZipFile(ARCHIVES / "final_results_2026-11-05.zip") as archive:
        for name in archive.namelist():
            if not name.startswith("results/full/"):
                raise ValueError(name)
            if args.full or not name.startswith(("results/full/null/", "results/full/h1/")):
                save(results, name.removeprefix("results/"), archive.read(name))
    bundle = ARCHIVES / f"{RUN}.tar.gz"
    save(results, bundle.name, bundle.read_bytes())
    with tarfile.open(bundle, "r:gz") as archive:
        for entry in archive:
            if entry.isdir():
                continue
            if not entry.isfile():
                raise ValueError(entry.name)
            save(results, Path(RUN) / entry.name, archive.extractfile(entry).read())
    print("Restored saved results. Run python scripts/check_defense_results.py to verify predictions.")


if __name__ == "__main__":
    main()
