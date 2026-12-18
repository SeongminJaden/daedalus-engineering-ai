"""Locate first clearance loss by tray, diagonal, target and bore plane."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_axis_registration import ROSTER
from scripts.workcell_frame_yaw import ORIGIN, ROOT, registration, rotate
from scripts.workcell_translation_path import intervals


def first(scene, radial, sign):
    keys = sorted(ROSTER)
    labels = [(str(group), keys[j], [0,8] if i%2 == 0 else [2,6])
              for group, _, indices, _ in scene.trays for i,j in enumerate(indices)]
    hits = []
    for i, slack in enumerate(scene.slack):
        path = intervals(slack, scene.normals, radial, sign)
        if not path["start_clear"]:
            continue
        distance = path["open_intervals_um"][0][1]
        if distance == 20 and path["end_clear"]:
            continue
        angle = sign*2*np.arcsin(distance/(2*np.linalg.norm(radial)))
        shift = (rotate(ORIGIN + radial*1e-6, angle)-ORIGIN)*1e6-radial
        residual = slack - scene.normals @ shift
        faces = np.flatnonzero(np.abs(residual)<1e-7)
        if not len(faces) or residual.min() < -1e-7:
            raise ValueError("No matching first contact plane")
        tray, target, diagonal = labels[i]
        hits.append(dict(index=i, tray=tray, target=target, diagonal=diagonal, distance_um=distance,
                         initial_gap_um=float(slack.min()), faces=faces.tolist(),
                         normals_xz=scene.normals[faces].tolist(), shift_xz_um=shift.tolist()))
    earliest = min((r["distance_um"] for r in hits), default=None)
    return dict(initially_clear=int((scene.slack.min(axis=1)>0).sum()), first_loss_um=earliest,
                witnesses=[r for r in hits if r["distance_um"] <= earliest+1e-7])


def study(visual, *, candidate=False):
    scene = registration(visual, candidate)
    source = registration((ROOT/"complex-workcell-001.glb").read_bytes(), True)
    if not np.array_equal(scene.axes, source.axes):
        raise ValueError("Collision axes differ")
    index = int(np.linalg.norm(scene.axes-ORIGIN, axis=1).argmax())
    radial = (scene.axes[index]-ORIGIN)*1e6
    return dict(schema="daedalus.workcell_first_contact.v1", source_sha256=source.digest,
                visual_sha256=scene.digest, collision_sha256=scene.ref["collision_sha256"],
                matches_web_400=scene.digest==scene.ref["visual_sha256"], diameter_mm=19.96,
                reference_index=index, cases=[dict(sign=s, source=first(source, radial, s),
                                                   visual=first(scene, radial, s)) for s in (-1,1)],
                scope="Initially clear commands only. Contact with the fixed polygonal bore at up to 20 um. "
                      "Plane indices follow the angularly sorted ring. Ties within 1e-7 um retained.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
