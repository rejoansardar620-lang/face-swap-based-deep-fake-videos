"""
download_datasets.py

Helper utility to:
- Validate presence of required datasets (per datasets.yaml)
- Optionally attempt to download plain HTTP(S) files listed in datasets.yaml
- Print instructions for gated downloads (Kaggle / gated research releases)

SECURITY & LICENSE NOTE:
This script does NOT bypass dataset registration or licensing. For gated datasets (e.g., DFDC on Kaggle, FaceForensics++),
read and follow the dataset license. Do not use this to circumvent terms of use.

Usage:
    python download_datasets.py --config src/preprocessing/dataset/datasets.yaml --check
    python download_datasets.py --config src/preprocessing/dataset/datasets.yaml --download-public
"""

import os
import argparse
import yaml
import requests
import shutil
from urllib.parse import urlparse
from pathlib import Path

def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def print_instructions(ds):
    print(f"\nDataset: {ds.get('name')} (id={ds.get('id')})")
    print(f"  Recommended path: {ds.get('recommended_path')}")
    license_info = ds.get('license', 'unknown')
    print(f"  License: {license_info}")
    print("  Instructions:")
    print(ds.get('local_instructions', '   - (no instructions provided)'))

def validate_paths(datasets):
    missing = []
    for ds in datasets:
        path = ds.get('recommended_path')
        if not path:
            continue
        if not os.path.exists(path):
            missing.append((ds.get('id'), path))
    return missing

def download_url(url, dest_path):
    # Download streamingly; avoid loading entire file into memory.
    print(f"Downloading {url} -> {dest_path}")
    ensure_dir(os.path.dirname(dest_path))
    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        with open(dest_path, "wb") as f:
            shutil.copyfileobj(r.raw, f)
    print("Download finished.")

def collect_public_urls(config):
    urls = []
    for ds in config.get("datasets", []):
        # allow optional 'url' field per dataset for direct downloads
        if ds.get("url"):
            urls.append((ds["url"], ds.get("recommended_path")))
    return urls

def main(args):
    config = load_config(args.config)
    datasets = config.get("datasets", [])
    print("Datasets defined in config:")
    for ds in datasets:
        print_instructions(ds)

    missing = validate_paths(datasets)
    if missing:
        print("\nMissing dataset paths:")
        for did, p in missing:
            print(f" - {did}: expected folder {p} (create and place downloads there)")

    if args.check:
        print("\nCheck complete. Follow instructions above for gated datasets.")
    if args.download_public:
        urls = collect_public_urls(config)
        if not urls:
            print("No direct public URLs found in config. Add 'url' fields for public files to attempt download.")
            return
        for url, dest in urls:
            # Build a sensible file name
            parsed = urlparse(url)
            filename = os.path.basename(parsed.path)
            dest_path = os.path.join(dest, filename) if dest else filename
            try:
                download_url(url, dest_path)
            except Exception as e:
                print(f"Failed to download {url}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate dataset presence and optionally download public files.")
    parser.add_argument("--config", default="src/preprocessing/dataset/datasets.yaml", help="Path to datasets.yaml")
    parser.add_argument("--check", action="store_true", help="Only validate presence and print instructions.")
    parser.add_argument("--download-public", action="store_true", help="Download direct public URLs listed in the config (if any).")
    args = parser.parse_args()
    main(args)
