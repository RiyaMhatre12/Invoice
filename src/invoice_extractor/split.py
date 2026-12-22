"""Deterministic, duplicate-aware 200/150 split. Uses page images only, never labels."""
import hashlib
import json

import pymupdf
from PIL import Image

from . import config
from .utils import sha256, write_json

HAMMING_LIMIT = 10  # out of 256 bits


def dhash(image: Image.Image, size: int = 16) -> int:
    pixels = list(image.convert("L").resize((size + 1, size), Image.LANCZOS).tobytes())
    value = 0
    for row in range(size):
        for col in range(size):
            i = row * (size + 1) + col
            value = (value << 1) | (pixels[i] > pixels[i + 1])
    return value


def fingerprint(path) -> tuple[str, int]:
    with pymupdf.open(path) as doc:
        pix = doc[0].get_pixmap(dpi=72, colorspace=pymupdf.csGRAY)
        image = Image.frombytes("L", (pix.width, pix.height), pix.samples)
    return sha256(path), dhash(image)


def group_duplicates(prints: dict[str, tuple[str, int]]) -> list[list[str]]:
    """Union-find over identical files or near-identical first pages."""
    parent = {i: i for i in prints}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    ids = sorted(prints)
    for n, a in enumerate(ids):
        for b in ids[n + 1:]:
            same_file = prints[a][0] == prints[b][0]
            if same_file or bin(prints[a][1] ^ prints[b][1]).count("1") <= HAMMING_LIMIT:
                parent[find(b)] = find(a)
    groups = {}
    for i in ids:
        groups.setdefault(find(i), []).append(i)
    return sorted(groups.values())


def assign(groups: list[list[str]], dev_size: int, seed: int) -> tuple[list[str], list[str]]:
    order = sorted(groups, key=lambda g: hashlib.sha256(f"{seed}:{g[0]}".encode()).hexdigest())
    dev, test = [], []
    for group in order:
        (dev if len(dev) + len(group) <= dev_size else test).extend(group)
    if len(dev) != dev_size:
        raise ValueError(f"Duplicate groups prevent an exact {dev_size}-document development set")
    return sorted(dev), sorted(test)


def create(ids: list[str]) -> dict:
    if config.MANIFEST.exists():
        raise FileExistsError("Split is already frozen. It must not be regenerated.")
    missing = [i for i in ids if not (config.PDF_DIR / f"{i}.pdf").exists()]
    if missing:
        raise FileNotFoundError(f"{len(missing)} PDFs missing (first: {missing[:5]}). Run: uv run invoice download")
    groups = group_duplicates({i: fingerprint(config.PDF_DIR / f"{i}.pdf") for i in ids})
    dev, test = assign(groups, config.DEV_SIZE, config.SEED)
    manifest = {
        "seed": config.SEED,
        "method": "page-1 dHash(256 bit) and file SHA-256 grouping; groups ordered by SHA-256(seed:id)",
        "hamming_limit": HAMMING_LIMIT,
        "development": dev,
        "test": test,
        "duplicate_groups": [g for g in groups if len(g) > 1],
    }
    write_json(config.MANIFEST, manifest)
    write_json(config.ARTIFACTS / "split_metadata.json", {"manifest_sha256": sha256(config.MANIFEST)})
    return manifest


def problems(manifest: dict, ids: list[str]) -> list[str]:
    dev, test = manifest["development"], manifest["test"]
    found = []
    if len(dev) != config.DEV_SIZE:
        found.append(f"development has {len(dev)} IDs")
    if len(test) != config.TEST_SIZE:
        found.append(f"test has {len(test)} IDs")
    if len(set(dev)) != len(dev) or len(set(test)) != len(test):
        found.append("duplicate IDs inside a group")
    if set(dev) & set(test):
        found.append("development and test overlap")
    if set(dev) | set(test) != set(ids):
        found.append("manifest does not cover exactly the dataset IDs")
    for group in manifest.get("duplicate_groups", []):
        if set(group) & set(dev) and set(group) & set(test):
            found.append(f"duplicate group straddles split: {group}")
    return found


def load() -> dict:
    if not config.MANIFEST.exists():
        raise FileNotFoundError("No split manifest. Run: uv run invoice split")
    recorded = json.loads((config.ARTIFACTS / "split_metadata.json").read_text())["manifest_sha256"]
    if sha256(config.MANIFEST) != recorded:
        raise ValueError("Split manifest changed after it was frozen")
    return json.loads(config.MANIFEST.read_text())
