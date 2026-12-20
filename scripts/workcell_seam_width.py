"""Measure detection at discrete normal openings without interpolating a visibility threshold."""
from hashlib import sha256
import json

from scripts.workcell_seam_normal import ANGLES, LAYOUTS, ROOT, controls_for_edges, evaluate, opening
from scripts.workcell_seam_roll import SHIFTS

PREVIOUS = "61b098334241702959b15a299447c736e300894ad07fe5b1101455b400793245"
WIDTHS_UM = (0, .25, .5, 1, 1.5, 2, 3, 4)


def summary(rows, name):
    trials = [(r["roll_deg"], x, hits) for r in rows if r["layout"] == name
              for x, hits in zip(SHIFTS, r["hits"], strict=True)]

    def first(detected):
        return next((dict(roll_deg=a, shift_um=x, hits=h) for a, x, h in trials if (h > 0) == detected), None)

    return dict(detections=sum(h > 0 for _, _, h in trials), first_detection=first(True),
                first_miss=first(False), hits=[h for _, _, h in trials])


def study():
    raw = (ROOT / "workcell-seam-normal-scan-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PREVIOUS:
        raise ValueError("Unexpected normal scan archive")
    prior = json.loads(raw)
    results = []
    for _, face, ref, normal, center in controls_for_edges():
        previous, = (r for r in prior["results"] if r["face"] == face)
        for width in WIDTHS_UM:
            _, blob, saved, projected = opening(ref, normal, width)
            digest = sha256(blob).hexdigest()
            if width == 2:
                if digest != previous["candidate_sha256"] or normal.tolist() != previous["scan_xz"]:
                    raise ValueError("Changed geometry at the reference opening")
                rows = previous["rows"]
            else:
                rows = evaluate([ref, saved], ref.faces, center, ANGLES, scan_xz=normal)
            results.append(dict(face=face, width_um=width, decoded_um=projected.tolist(),
                                candidate_sha256=digest, layouts={name: summary(rows, name) for name in LAYOUTS}))
    return dict(schema="daedalus.seam_width.v1", prior_sha256=PREVIOUS, views=len(ANGLES)*len(SHIFTS),
                roll_deg=list(ANGLES), scan_um=list(SHIFTS), results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
