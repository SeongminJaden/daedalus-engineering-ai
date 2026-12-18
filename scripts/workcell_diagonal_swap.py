"""Change registration diagonals at the first observed contact and check the entire tray."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_first_contact import ORIGIN, ROOT, ROSTER, first, registration


def compare(scene, hit):
    keys = sorted(ROSTER)
    labels = [(str(group), keys[j]) for group, _, indices, _ in scene.trays for j in indices]
    i = hit["index"]
    if labels[i] != (hit["tray"], hit["target"]) or labels[i] != labels[i ^ 1]:
        raise ValueError("Mismatched target")
    gaps = (scene.slack-scene.normals @ hit["shift_xz_um"]).min(axis=1)
    if abs(gaps[i]) > 1e-7:
        raise ValueError("Contact was not reproduced")
    rows = []
    for j, (tray, target) in enumerate(labels):
        if tray != hit["tray"] or j%2 != i%2:
            continue
        if labels[j ^ 1] != labels[j] or not np.array_equal(scene.axes[j], scene.axes[j ^ 1]):
            raise ValueError("Swapping diagonals changed the bore")
        rows.append(dict(target=target, original_um=float(gaps[j]), alternate_um=float(gaps[j ^ 1])))
    return dict(witness=hit, alternate_index=i ^ 1, alternate_diagonal=[2,6] if i%2==0 else [0,8],
                alternate_gap_um=float(gaps[i ^ 1]), tray_gaps=rows,
                gained=[r["target"] for r in rows if r["original_um"] <= 1e-7 < r["alternate_um"]],
                lost=[r["target"] for r in rows if r["alternate_um"] <= 1e-7 < r["original_um"]])


def study(visual, *, candidate=False):
    scene = registration(visual, candidate)
    source = registration((ROOT/"complex-workcell-001.glb").read_bytes(), True)
    if not np.array_equal(scene.axes, source.axes):
        raise ValueError("Collision axes differ")
    index = int(np.linalg.norm(scene.axes-ORIGIN, axis=1).argmax())
    radial = (scene.axes[index]-ORIGIN)*1e6
    def evaluate(frame, sign):
        return [compare(frame,h) for h in first(frame, radial, sign)["witnesses"]]
    return dict(schema="daedalus.workcell_diagonal_swap.v1", source_sha256=source.digest,
                visual_sha256=scene.digest, collision_sha256=scene.ref["collision_sha256"],
                matches_web_400=scene.digest==scene.ref["visual_sha256"], diameter_mm=19.96,
                cases=[dict(sign=s,source=evaluate(source,s),visual=evaluate(scene,s)) for s in (-1,1)],
                scope="Each geometry uses its own first loss. Keep its offset fixed for both diagonals. "
                      "Gaps at or below 1e-7 um count as blocked. Retrospective geometric diagnostic.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
