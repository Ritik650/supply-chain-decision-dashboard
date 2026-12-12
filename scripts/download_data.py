"""Download the DataCo Smart Supply Chain dataset (Mendeley Data v5) into data/raw/.

Source: Constante, F., Silva, F., Pereira, A. (2019). DataCo SMART SUPPLY CHAIN FOR
BIG DATA ANALYSIS. Mendeley Data, V5. https://doi.org/10.17632/8gx2fvg2k6.5 (CC BY 4.0)

Each file's SHA-256 is pinned below, as Mendeley's public API reported it on 12 December 2026,
so every copy is checked against the exact files the analysis was built from, whichever source
it came from:

  mendeley  Mendeley's public API, then its download links (the publisher).
  mirror    The same files, unmodified, attached to this repository's GitHub release
            data-dataco-v5. Mendeley refuses some networks, GitHub's CI runners among them.
  auto      Mendeley first, the mirror for any file Mendeley does not serve. The default.

Usage:
    python scripts/download_data.py                    # main CSV + data dictionary
    python scripts/download_data.py --all              # also the 95 MB web access log (optional Q5)
    python scripts/download_data.py --source mirror    # skip Mendeley
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import requests

DATASET_ID = "8gx2fvg2k6"
VERSION = 5
API = f"https://data.mendeley.com/public-api/datasets/{DATASET_ID}/files?folder_id=root&version={VERSION}"
MIRROR = "https://github.com/Ritik650/supply-chain-decision-dashboard/releases/download/data-dataco-v5/{name}"

# name: (size in bytes, SHA-256)
FILES = {
    "DataCoSupplyChainDataset.csv": (95910149, "fa6d022ed437155e1a2f0378710602848703c8a7f203f7ff5d77805bf8480aa6"),
    "DescriptionDataCoSupplyChain.csv": (3444, "9828e34669bd6d77e3b4463364cc44a5d52446b5e246fc258758cfe592566c4b"),
    "tokenized_access_logs.csv": (95446364, "7a4372df63a1e87f5add68bc036bb6064db09069998f25a679aec39f1a8d7765"),
}
REQUIRED = ["DataCoSupplyChainDataset.csv", "DescriptionDataCoSupplyChain.csv"]
OPTIONAL = ["tokenized_access_logs.csv"]

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url: str, dest: Path, expected_size: int) -> None:
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            done = 0
            with tmp.open("wb") as f:
                for chunk in r.iter_content(chunk_size=1 << 20):
                    f.write(chunk)
                    done += len(chunk)
                    pct = 100 * done / expected_size if expected_size else 0
                    print(f"\r  {dest.name}: {done / 1e6:6.1f} MB ({pct:5.1f}%)", end="", flush=True)
        print()
        tmp.replace(dest)
    finally:
        tmp.unlink(missing_ok=True)


def mendeley_links() -> dict[str, str]:
    """Download URLs from Mendeley's API, or an empty dict when Mendeley does not answer."""
    try:
        response = requests.get(API, headers={"Accept": "application/json"}, timeout=30)
        response.raise_for_status()
        files = response.json()
    except (requests.RequestException, ValueError) as error:
        print(f"  Mendeley API unavailable: {error}", file=sys.stderr)
        return {}
    links = {}
    for f in files:
        name, meta = f["filename"], f["content_details"]
        if name in FILES and meta["sha256_hash"] != FILES[name][1]:
            # The publisher changed a file: keep to the pinned copy, which the findings were built from.
            print(f"  {name}: Mendeley now reports a different SHA-256, so it is taken from the mirror", file=sys.stderr)
            continue
        links[name] = meta["download_url"]
    return links


def fetch(name: str, sources: list[tuple[str, str]]) -> bool:
    """Try each (label, url) in turn until one gives the pinned file. True on success."""
    size, expected = FILES[name]
    dest = RAW_DIR / name
    for label, url in sources:
        print(f"  {name}: from {label}")
        try:
            download(url, dest, size)
        except requests.RequestException as error:
            print(f"  {name}: {label} failed: {error}", file=sys.stderr)
            continue
        got = sha256(dest)
        if got == expected:
            print(f"  {name}: hash OK")
            return True
        print(f"  {name}: SHA-256 mismatch from {label} ({got} != {expected})", file=sys.stderr)
        dest.unlink()
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--all", action="store_true", help="also download the optional access-log file")
    parser.add_argument("--source", choices=["auto", "mendeley", "mirror"], default="auto",
                        help="where to download from (default: Mendeley, then the mirror)")
    args = parser.parse_args()

    wanted = REQUIRED + (OPTIONAL if args.all else [])
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    todo = []
    for name in wanted:
        dest = RAW_DIR / name
        if dest.exists() and sha256(dest) == FILES[name][1]:
            print(f"  {name}: already present, hash OK")
        else:
            todo.append(name)
    if not todo:
        return 0

    links = mendeley_links() if args.source in ("auto", "mendeley") else {}
    failed = []
    for name in todo:
        sources = []
        if name in links:
            sources.append(("Mendeley", links[name]))
        if args.source in ("auto", "mirror"):
            sources.append(("the GitHub release mirror", MIRROR.format(name=name)))
        if not fetch(name, sources):
            failed.append(name)
    if failed:
        print(f"Could not download: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
