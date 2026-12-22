"""Compare fixed tool contact heights against pose-refitted WEB 400 roller patches."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts.workcell_label_transfer import ROOT, sample, sites
from scripts.workcell_reuse import load

PARENTS = {
    "workcell-roller-transfer-v1.json": "805a4953cf8d2c7bd43918a6fe2bfda0e63126ff9fd0e511c8339867a7eb8484",
    "workcell-roller-phase-bound-v1.json": "87a00a2f97c0ed404a800f82fd7cdb22a1a61624ede5bff3601899582e4e0067",
}
LIMIT = .1


def contact(source, target):
    if source.shape != target.shape or not np.isfinite([source, target]).all():
        raise ValueError("Incomplete contact patch")
    delta = target - source
    shift = float(target.max() - source.max())
    return dict(first_touch_shift_mm=shift, source_peak_index=int(source.argmax()),
                export_peak_index=int(target.argmax()), point_shifts_mm=delta.tolist(),
                point_peak_mm=float(abs(delta).max()), outside_points=int(sum(abs(delta) > LIMIT)),
                first_touch="early" if shift > LIMIT else "late" if shift < -LIMIT else "within")


def study(directory):
    controls = {}
    for file, digest in PARENTS.items():
        raw = (ROOT / file).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Changed fit archive")
        for row in json.loads(raw)["cases"]:
            if row.get("suffix_only"):
                continue
            controls[row["roller"]] = row.get("full", row)["decision"]
    points = [p for p in sites() if p[0].startswith("roller-")]
    offsets = np.array([(x,z) for x in (-8,-4,-1,0,1,4,8) for z in (-1,0,1)])
    hashes = json.loads((ROOT / "workcell-web-400.json").read_bytes())["geometry"]

    def scan(file, key):
        raw = (directory / file).read_bytes()
        if sha256(raw).hexdigest() != hashes[key]["sha256"]:
            raise ValueError("Changed scene")
        return sample(load(raw), points=points, offsets=offsets/1000)

    source, original = scan("workcell.glb", "source")
    target, observed = scan("workcell_glb.low.glb", "export")
    rows = []
    excluded = []
    for i, (name, _, _) in enumerate(points):
        roller = int(name[-2:])
        if not np.all(original[i] == name):
            raise ValueError("Unexpected source owner")
        if not np.all(observed[i] == name):
            excluded.append(dict(roller=roller, owners=sorted(set(observed[i]))))
            continue
        rows.append(dict(roller=roller, refit=controls[roller],
                         **contact(source[i]*1000, target[i]*1000)))
    if {r["roller"] for r in rows} != set(controls):
        raise ValueError("Changed fit population")
    return dict(schema="daedalus.roller_contact.v1", parents=PARENTS, limit_mm=LIMIT,
                offsets_xz_mm=offsets.tolist(), cases=rows, excluded=excluded,
                scope="WEB 400. A horizontal tool descending along negative Y touches the highest "
                "sampled point first. Positive shift means earlier contact. Fixed world frame, "
                "sampled geometry only. No continuous collision, force or physical measurement.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
