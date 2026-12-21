"""Score archived edge-reference decisions against native source bore triangles."""
import json
import numpy as np

from scripts.workcell_tray_threshold import CENTRE, fixture, load, native_gaps, observe, read, select

PARENT = "4b88425c0f9bf864b5dc4cf4b8c26c3e17cb9807572b1f5b6ccb0437334cb571"


def score(gaps, accepted):
    hits = gaps[accepted] <= 0
    return dict(accepted=int(accepted.sum()), contact_phases=int(hits.any(axis=1).sum()),
                contacts=int(hits.sum()), by_bore=hits.sum(axis=0).tolist(),
                minimum_gap_um=float(gaps[accepted].min()) if hits.size else None)


def study():
    parent = json.loads(read("workcell-tray-calibration-400.json", PARENT))
    digest, names, arms, *_ = fixture()
    source = load(read("complex-workcell-001.glb", digest))
    rows = []
    for width in (2048,4096):
        phases, points = observe(width,[20]*4)
        direct, _, centre, turn = select(points)
        if not direct.all() or len(phases) != parent["phases_per_tray"]:
            raise ValueError("Marker mismatch")
        for tray in range(4):
            base, = [r["scores"] for r in parent["rows"] if r["width_px"] == width and r["tray"] == tray]
            for mode, shift in (("slip",0),("rigid",20)):
                residual = centre-CENTRE-shift
                gaps = native_gaps(source, names, arms, tray, residual, turn)
                masks = {}
                for key, value in base.items():
                    masks[key] = abs(residual-complex(*value["bias_xz_um"])) <= parent["threshold_um"]
                    if masks[key].sum() != value[mode]:
                        raise ValueError("Archived gate mismatch")
                masks["additional_edges"] = masks["edge_raw"] & ~masks["raw"]
                scores = {k:score(gaps, mask) for k,mask in masks.items()}
                rows.append(dict(width_px=width, tray=tray, motion=mode, scores=scores,
                                 edge_slips=[dict(phase_px=phases[i].tolist(),
                                                  contact_indices=np.flatnonzero(gaps[i]<=0).tolist())
                                             for i in np.flatnonzero(masks["edge_raw"]) if mode=="slip"]))
    return dict(schema="daedalus.workcell_edge_contacts.v1", parent_sha256=PARENT,
                source_sha256=digest, rows=rows, pin_diameter_um=19960,
                scope="Synthetic camera phases. All nine source bushings per accepted tray. "
                      "Additional edges exclude phases accepted with the raw nine-site median.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
