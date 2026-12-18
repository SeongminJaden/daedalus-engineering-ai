"""Choose one marker diagonal per tray for a bounded translation of either sign."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_frame_yaw import ORIGIN, ROOT, registration


def envelope(radial, normals, limit):
    """Maximum outward projection of either reference chord on each unit normal."""
    radius = np.linalg.norm(radial)
    if not 0 <= limit <= 2*radius or radius == 0:
        raise ValueError("Invalid chord bound")
    if not np.allclose(np.linalg.norm(normals, axis=1), 1., atol=1e-12, rtol=0):
        raise ValueError("Unit normals required")
    angle = 2*np.arcsin(limit/(2*radius))
    along = normals @ radial
    across = normals @ np.array([-radial[1], radial[0]])
    # Each projection is largest at alignment or the nearest endpoint of the arc.
    theta = np.clip(np.arctan2(across, along), -angle, angle)
    return -2*along*np.sin(theta/2)**2 + across*np.sin(theta)


def evaluate(scene, projection):
    result = []
    start = 0
    for group, _, indices, _ in scene.trays:
        options = []
        for parity, markers in enumerate(([0,8],[2,6])):
            slack = scene.slack[start+parity:start+len(indices):2]
            margins = (slack-projection).min(axis=1)
            options.append(dict(diagonal=markers, minimum_um=float(margins.min()),
                                initially_blocked=int((slack.min(axis=1)<=0).sum()),
                                always_clear=int((margins>0).sum()), target_margins_um=margins.tolist()))
        start += len(indices)
        best = max(x["minimum_um"] for x in options)
        result.append(dict(tray=str(group), options=options,
                           selected=[i for i,x in enumerate(options) if x["minimum_um"]==best]))
    return result


def study(visual, *, candidate=False):
    frame = registration(visual, candidate)
    source = registration((ROOT/"complex-workcell-001.glb").read_bytes(), True)
    if not np.array_equal(frame.axes,source.axes) or not np.array_equal(frame.normals,source.normals):
        raise ValueError("Collision frames differ")
    index = int(np.linalg.norm(frame.axes-ORIGIN, axis=1).argmax())
    radial = (frame.axes[index]-ORIGIN)*1e6
    cases = []
    for limit in (0,5,10,15,20):
        projection = envelope(radial, frame.normals, limit)
        original, exported = (evaluate(s, projection) for s in (source, frame))
        def count(choices, outcomes):
            # Use the lower option index on exact ties for this deployment comparison only.
            return sum(b["options"][a["selected"][0]]["always_clear"]
                       for a,b in zip(choices, outcomes, strict=True))
        cases.append(dict(limit_um=limit, source=original, visual=exported,
                          source_clear=count(original,original), visual_clear=count(exported,exported),
                          visual_clear_with_source_choice=count(original,exported)))
    return dict(schema="daedalus.workcell_diagonal_policy.v1", source_sha256=source.digest,
                visual_sha256=frame.digest, collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"], diameter_mm=19.96,
                reference_index=index, cases=cases,
                scope="Offline geometric selection with known collision axes. Maximize minimum signed gap "
                      "over all five targets and both continuous chord directions including zero. "
                      "Selected indices address options in order. Preserve exact ties.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
