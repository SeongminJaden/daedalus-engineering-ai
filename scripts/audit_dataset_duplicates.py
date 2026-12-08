"""Find repeated source identities and geometry across dataset ZIP archives."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import zipfile
from collections import defaultdict
from pathlib import Path


ASSET_SUFFIXES = {
    ".3mf", ".bin", ".dae", ".exr", ".fbx", ".glb", ".gltf", ".hdr",
    ".jpeg", ".jpg", ".ktx2", ".mtl", ".obj", ".ply", ".png", ".stl",
    ".step", ".stp", ".tif", ".tiff", ".usd", ".usda", ".usdc", ".usdz",
    ".webp",
}
SOURCE_ID_FIELDS = {"source_id", "part_id"}
SOURCE_HASH_FIELDS = {"source_sha256", "source_stl_sha256", "source_step_sha256"}
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _manifest_values(value):
    if isinstance(value, dict):
        for key, child in value.items():
            normalized = key.lower()
            if normalized in SOURCE_ID_FIELDS and isinstance(child, str) and child.strip():
                yield "source_id", child.strip()
            elif normalized in SOURCE_HASH_FIELDS and isinstance(child, str):
                if SHA256_RE.fullmatch(child):
                    yield "source_sha256", child.lower()
            yield from _manifest_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from _manifest_values(child)


def _sha256(stream):
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def _duplicate_groups(groups):
    duplicates = []
    for value, occurrences in sorted(groups.items()):
        archives = {item["archive"] for item in occurrences}
        if len(archives) > 1:
            duplicates.append({
                "value": value,
                "occurrences": sorted(occurrences,
                                      key=lambda item: (item["archive"], item["member"])),
            })
    return duplicates


def audit_archives(paths):
    """Audit JSON source IDs/hashes and exact mesh bytes across ZIP archives."""
    archives = sorted({Path(path).resolve() for path in paths})
    if not archives:
        raise ValueError("Provide at least one ZIP archive")

    source_ids = defaultdict(list)
    source_hashes = defaultdict(list)
    asset_hashes = defaultdict(list)
    warnings = []
    for path in archives:
        archive_name = path.as_posix()
        try:
            with zipfile.ZipFile(path) as archive:
                for info in archive.infolist():
                    if info.is_dir():
                        continue
                    member = info.filename
                    occurrence = {"archive": archive_name, "member": member}
                    suffix = Path(member).suffix.lower()
                    if suffix in ASSET_SUFFIXES:
                        with archive.open(info) as stream:
                            asset_hashes[_sha256(stream)].append(occurrence)
                    elif suffix == ".json":
                        try:
                            manifest = json.loads(archive.read(info))
                        except (UnicodeDecodeError, json.JSONDecodeError) as error:
                            warnings.append({"archive": archive_name,
                                             "member": member,
                                             "error": str(error)})
                            continue
                        for kind, value in _manifest_values(manifest):
                            groups = source_ids if kind == "source_id" else source_hashes
                            groups[value].append(occurrence)
        except (OSError, zipfile.BadZipFile) as error:
            raise ValueError(f"Cannot read ZIP archive {path}: {error}") from error

    report = {
        "schema_version": 1,
        "archives_checked": [path.as_posix() for path in archives],
        "asset_extensions_checked": sorted(ASSET_SUFFIXES),
        "duplicate_source_ids": _duplicate_groups(source_ids),
        "duplicate_source_sha256": _duplicate_groups(source_hashes),
        "duplicate_asset_sha256": _duplicate_groups(asset_hashes),
        "warnings": warnings,
    }
    report["status"] = "duplicates_found" if any(
        report[key] for key in ("duplicate_source_ids", "duplicate_source_sha256",
                                "duplicate_asset_sha256")) else "unique"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        report = audit_archives(args.archives)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))
    return 1 if report["status"] == "duplicates_found" else 0


if __name__ == "__main__":
    raise SystemExit(main())
