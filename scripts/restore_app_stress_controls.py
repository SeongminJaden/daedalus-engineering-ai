"""Recreate pinned synthetic APP stress controls without overwriting files."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.audit_app_stress_texture import ROOT, MANIFEST_SHA
from scripts.benchmark_app_stress_sources import CASES
from scripts.prepare_app_stress_surface import make_surface


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def save_verified(path, blob, expected):
    if digest(blob) != expected:
        raise ValueError(f"Generated digest mismatch: {path.name}")
    if path.exists():
        if digest(path.read_bytes()) != expected:
            raise ValueError(f"Existing file differs: {path.name}")
        return "already_verified"
    with path.open("xb") as output:
        output.write(blob)
    return "created"


def restore(directory):
    raw = (ROOT / "docs/physical_ai/app-stress-inputs-001.json").read_bytes()
    if digest(raw) != MANIFEST_SHA:
        raise ValueError("Changed source manifest")
    manifest = {r["file"]: r for r in json.loads(raw)["cases"]}
    directory.mkdir(parents=True, exist_ok=True)
    results = []
    for name in CASES:
        row = manifest[name]
        path = directory / name
        if path.exists():
            if digest(path.read_bytes()) != row["sha256"]:
                raise ValueError(f"Existing file differs: {name}")
            status = "already_verified"
        else:
            blob = make_surface(row["cells"], row["pixels"]).export(file_type="glb")
            status = save_verified(path, blob, row["sha256"])
        results.append(dict(file=name, status=status))
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output-dir", required=True, type=Path)
    args = p.parse_args()
    print(json.dumps(restore(args.output_dir), indent=2))
