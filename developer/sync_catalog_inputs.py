"""Project a pinned public catalog into the two static inputs and the lookup runtime."""
from __future__ import annotations
import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
EXPORT = "export/library-v0.1-2026-09-11.json"
REPOSITORY = "https://github.com/JasperYubo/Fanqiang-Guide"
FIELDS = ("id", "name", "aliases", "kind", "summary", "platforms", "ecosystems", "official_urls",
          "repository", "verification", "compatibility", "relations", "maintenance", "tags",
          "updated_at", "availability_review", "repository_identity")

def encoded(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

def generate(revision):
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Expected a full catalog commit")
    raw = (ROOT / EXPORT).read_bytes()
    pinned = subprocess.check_output(["git", "show", revision + ":" + EXPORT], cwd=ROOT)
    if json.loads(pinned) != json.loads(raw):
        raise ValueError("Catalog differs from its pinned export")
    records = json.loads(raw)
    directory = ROOT / "apps/site/public/data"
    old = json.loads((directory / "categories.json").read_bytes())
    kinds = Counter(r["kind"] for r in records)
    categories = [{**cat, "count": kinds.pop(cat["kind"])} for cat in old["items"]]
    if kinds:
        raise ValueError("Missing category metadata: " + ", ".join(kinds))
    checked = max(r["verification"]["checked_at"] for r in records)
    source = {"repository": REPOSITORY, "revision": revision, "path": EXPORT.split("/")[-1],
              "source_url": f"{REPOSITORY}/blob/{revision}/{EXPORT}", "sha256": hashlib.sha256(pinned).hexdigest(),
              "snapshot_date": checked}
    common = {"schema_version": "1.1", "updated_at": checked, "source": source}
    items = []
    for row in records:
        card = "export/cards/" + row["id"] + "-v0.1-2026-09-11.md"
        items.append({**{key: row[key] for key in FIELDS if key in row},
                      "source_url": f"{REPOSITORY}/blob/main/{card}",
                      "source_snapshot_url": f"{REPOSITORY}/blob/{revision}/{card}",
                      "reference_sources": row["discovery_sources"]})
    coverage = Counter(item["verification"]["status"] for item in items)
    payloads = {"library.json": encoded({**common, "coverage": {"total": len(items), **coverage},
                                        "categories": categories, "items": items}),
                "categories.json": encoded({**common, "items": categories})}
    return raw, payloads

def sync(revision, write):
    raw, payloads = generate(revision)
    outputs = {ROOT / "apps/lookup/runtime/library.json": raw}
    for directory in ("apps/site/public/data", "apps/lookup/public/data"):
        for filename, body in payloads.items():
            path = ROOT / directory / filename
            outputs[path] = body
            outputs[path.with_suffix(".json.gz")] = gzip.compress(body, mtime=0)
    for path, body in outputs.items():
        if path.exists() and (gzip.decompress(path.read_bytes()) == gzip.decompress(body)
                              if path.suffix == ".gz" else path.read_bytes() == body):
            continue
        if not write:
            raise ValueError("Stale catalog projection: " + str(path.relative_to(ROOT)))
        path.write_bytes(body)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", help="Commit containing the approved export")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    revision = args.revision or json.loads((ROOT / "apps/site/public/data/library.json").read_bytes())["source"]["revision"]
    sync(revision, args.write)
