"""Join archived WEB source fingerprints to two offline APP fixture manifests."""
import argparse
import json
import re
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def web_sources():
    sources = {}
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
    for job in (411, 413, 415):
        source, = ROOT.glob(f"*-{job}-source.glb")
        sources[job] = sha256(source.read_bytes()).hexdigest()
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
    parser.add_argument("--stress-dir", type=Path, help="Also verify regenerated surface bytes")
    print(json.dumps(index(web_sources(), fixtures(parser.parse_args().stress_dir)), indent=2))
