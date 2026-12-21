"""Separate same-export translation cancellation from spatial transfer on Job 400."""
import json
import numpy as np

from scripts.workcell_tray_threshold import CENTRE, RINGS, fixture, observe, read, select

PARENT = "cbc34eafcf446353c201e96d71f1950a695ab9ac23d1f634b437014c5ab27400"


def references(offsets):
    # Row-major 3 x 3 layout. Calibrate on the corners and centre, probe the edges.
    median = np.median(offsets, axis=0)
    even = np.median(offsets[::2], axis=0)
    odd = np.median(offsets[1::2], axis=0)
    return dict(raw=median, same_sites=median-median, edge_probe=odd-even, edge_raw=odd)


def study():
    parent = json.loads(read("workcell-tray-threshold-400.json", PARENT))
    rings = json.loads(read("workcell-ring-center-400.json", RINGS))
    digest, names, *_ = fixture()
    if digest != rings["source_sha256"] or names != [f"bushing-{i}-{j}" for i in range(4) for j in range(9)]:
        raise ValueError("Fixture mismatch")
    centres = {(r["scene"], r["method"], r["name"]): np.array(r["offset_xz_m"]) for r in rings["rows"]}
    offsets = np.array([centres["export","inner",n]-centres["source","box",n] for n in names]).reshape(4,9,2)*1e6
    rows = []
    for width in (2048,4096):
        phases, points = observe(width,[20]*4)
        direct, _, centre, _ = select(points)
        if not direct.all() or len(phases) != parent["phases_per_tray"]:
            raise ValueError("Marker mismatch")
        for tray, sites in enumerate(offsets):
            control, = [r["grid"][10] for r in parent["results"]
                        if r["width_px"] == width and r["held_tray"] == tray]
            scores = {}
            for mode, bias in references(sites).items():
                residual = centre-CENTRE-complex(*bias)
                rigid = abs(residual-20)
                scores[mode] = dict(bias_xz_um=bias.tolist(), min_rigid_distance_um=float(rigid.min()),
                                    rigid=int((rigid<=10).sum()), slip=int((abs(residual)<=10).sum()))
            if any(scores["raw"][k] != control[k] for k in ("rigid","slip")):
                raise ValueError("Prior gate decisions changed")
            rows.append(dict(width_px=width, tray=tray, scores=scores))
    return dict(schema="daedalus.workcell_tray_calibration.v1", parent_sha256=PARENT, rings_sha256=RINGS,
                offsets_xz_um=offsets.tolist(), rows=rows, phases_per_tray=len(phases), threshold_um=10,
                scope="Synthetic marker agreement only. Known nominal registration on one archived export. "
                      "Same sites cancel exactly. Edge probe subtracts even-site bias from odd-site median.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
