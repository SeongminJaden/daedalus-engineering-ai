"""Join archived WEB source fingerprints to two offline APP fixture manifests."""
import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def canonical_glb_digest(blob):
    """Ignore JSON formatting, key order and the exporter name only."""
    from scripts.prepare_animated_slide import parse

    document, binary = parse(blob)
    if isinstance(document.get("asset"), dict):
        document["asset"].pop("generator", None)
    description = json.dumps(document, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return sha256(len(description).to_bytes(8, "big") + description + binary).hexdigest()


def archived_scene_matches(blob, sources):
    """Check available original GLBs after verifying their recorded byte hashes."""
    fingerprint = canonical_glb_digest(blob)
    matches = []
    checked = []
    for path in sorted(ROOT.glob("*-???-source.glb")):
        job = int(path.name[-14:-11])
        original = path.read_bytes()
        if sources.get(job) != sha256(original).hexdigest():
            raise ValueError(f"Unverified archived source for job {job}")
        checked.append(job)
        if canonical_glb_digest(original) == fingerprint:
            matches.append(job)
    return dict(checked_jobs=sorted(checked), matching_jobs=sorted(matches))


def web_sources():
    with ZipFile(ROOT / "keyed-shaft-assembly-001.zip") as archive:
        hub = archive.read("inputs/hub.glb")
    sources = {
        339: sha256(hub).hexdigest(),
        # Original generator output pinned in the material-spheres-001 execution record.
        396: "724a98e4333b82548a29bfec5887b58e6f128e8607094d994039b9f0e7786ae4",
    }
    for job in (411, 413, 415):
        source, = ROOT.glob(f"*-{job}-source.glb")
        sources[job] = sha256(source.read_bytes()).hexdigest()
    for path in sorted(ROOT.glob("*-web-???.json")):
        job = int(path.stem[-3:])
        data = json.loads(path.read_bytes())
        if job in (405, 613):
            digest = data["source_sha256"]
        elif job == 402:
            digest = data["mixed"]["audit"]["sha256"]
        else:
            container = {348: "measurements", 400: "geometry"}.get(job)
            digest = (data[container] if container else data)["source"]["sha256"]
        if sources.setdefault(job, digest) != digest:
            raise ValueError(f"Conflicting records for {job}")
    return sources


def checked(row, content):
    if len(content) != row["bytes"] or sha256(content).hexdigest() != row["sha256"]:
        raise ValueError(row["file"])
    return row


def fixtures(stress_dir):
    with ZipFile(ROOT / "app-workcell-001.zip") as archive:
        for row in json.loads(archive.read("manifest.json"))["cases"]:
            yield checked(row, archive.read(row["file"]))
    for row in json.loads((ROOT / "app-stress-inputs-001.json").read_bytes())["cases"]:
        if stress_dir:
            checked(row, (stress_dir / row["file"]).read_bytes())
        yield row


def lookup(path, sources):
    with path.open("rb") as stream:
        if stream.read(4) != b"glTF":
            raise ValueError("Expected a binary glTF file")
        digest = sha256(b"glTF")
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    matches = sorted(job for job, value in sources.items() if value == digest.hexdigest())
    return dict(sha256=digest.hexdigest(), indexed_jobs=len(sources), matching_jobs=matches,
                status="previous_input" if matches else "no_exact_match")


def index(sources, rows):
    groups = {}
    for job, digest in sorted(sources.items()):
        if not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError(job)
        groups.setdefault(digest, []).append(job)
    matches = []
    seen = set()
    for row in rows:
        digest = row["sha256"]
        if digest in seen or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError(row["file"])
        seen.add(digest)
        if digest in groups:
            matches.append(dict(file=row["file"], sha256=digest, jobs=groups[digest]))
    return dict(schema="daedalus.beta_input_index.v1", app_fixture_count=len(seen),
                web_jobs=sorted(sources), web_distinct_inputs=len(groups),
                repeated_inputs=[jobs for jobs in groups.values() if len(jobs)>1],
                matches=matches)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--lookup", type=Path, help="Check one local GLB against archived WEB input hashes")
    mode.add_argument("--stress-dir", type=Path, help="Also verify regenerated surface bytes")
    args = parser.parse_args()
    sources = web_sources()
    report = lookup(args.lookup, sources) if args.lookup else index(sources, fixtures(args.stress_dir))
    print(json.dumps(report, indent=2))
