"""Compare three subdivisions of a single triangle under the same camera arithmetic."""
import argparse
import json
from pathlib import Path

from scripts.seam_negative_control import ROOT, checked, study as replay
from scripts.workcell_seam_normal import inward

PRIOR = "a200da9b1d74ae3c39c7b3d5d2b3ba775ac23047f87e5fc6209bcebb43316e83"


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-negative-control-v1.json", PRIOR))
    cases = []
    for edge in range(3):
        shifts = []

        def measure(source, current, original):
            normal = inward(source.triangles[0])
            shifts.append(float((current-original)[[0,2]] @ normal * 1e6))

        result = replay(directory, edge=edge, observe=measure)
        if edge == 0 and result != prior:
            raise ValueError("Changed seam-edge replay")
        rows = []
        for r, base, shift in zip(result["results"], prior["results"], shifts, strict=True):
            if any(r[key] != base[key] for key in ("view", "translation_m", "mode", "valid")):
                raise ValueError("Unpaired views")
            rows.append(dict(view=r["view"], translation_m=r["translation_m"], mode=r["mode"],
                             normal_shift_um=shift, peak=r["peak"], status=r["status"]))
        cases.append(dict(edge=edge, files=result["split_files"], counts=result["counts"], results=rows))
    return dict(schema="daedalus.seam_split_edges.v1", parent_sha256=PRIOR, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
