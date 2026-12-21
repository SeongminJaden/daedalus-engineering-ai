"""Select a secondary gate using +X slip at 2048 px. Freeze before changing view or direction."""
import json
import numpy as np

from scripts.workcell_edge_contacts import CENTRE, PARENT, fixture, load, native_gaps, observe, read, select

MOTION = "4308f62db6e9a9b22bf83cf79c84c0edf70fdf19698cea5282427e9478419948"


def fit(grid):
    return max((r["limit_um"] for r in grid if r["contacts"] == 0), default=0)


def observations(width, shift, source, names, arms, bias, *, withheld=None):
    phases, points = observe(width,[shift]*4)
    direct, recovered, centre, turn = select(points)
    if len(phases) != 256 or recovered.any() or (withheld is None and not direct.all()):
        raise ValueError("Marker decisions changed")
    if withheld is not None:
        withheld.extend(phases[~direct].tolist())
        centre, turn = centre[direct], turn[direct]
    for tray, offset in enumerate(bias):
        for case, motion in (("slip",0),("rigid",shift)):
            residual = centre-CENTRE-motion
            error = residual-offset
            gaps = native_gaps(source,names,arms,tray,residual,turn)
            hits = (gaps<=0).sum(axis=1)
            if case=="rigid" and hits.any():
                raise ValueError("Unexpected rigid interference")
            yield tray, case, error, hits


def evaluate(width, shift, source, names, arms, bias):
    grids = {}
    for rule in ("radial","x"):
        grids[rule] = [dict(limit_um=k, rigid=0, slip=0, contacts=0) for k in range(11)]
    for _, case, error, hits in observations(width, shift, source, names, arms, bias):
        for rule, metric in (("radial",abs(error)),("x",abs(error.real))):
            for r in grids[rule][1:]:
                mask = (abs(error)<=10) & (metric<=r["limit_um"])
                r[case] += int(mask.sum())
                r["contacts"] += int(hits[mask].sum())
    return grids


def inputs():
    parent = json.loads(read("workcell-tray-calibration-400.json",PARENT))
    digest,names,arms,*_ = fixture()
    source = load(read("complex-workcell-001.glb",digest))
    bias = []
    for tray in range(4):
        b, = {tuple(r["scores"]["edge_raw"]["bias_xz_um"]) for r in parent["rows"] if r["tray"]==tray}
        bias.append(complex(*b))
    return digest,source,names,arms,bias


def study():
    motion = json.loads(read("workcell-edge-motion-400.json",MOTION))
    digest,source,names,arms,bias = inputs()
    def run(width,shift):
        return evaluate(width,shift,source,names,arms,bias)
    training = run(2048,20)
    limits = {k:fit(v) for k,v in training.items()}
    rows = []
    for width, angle in [(2048,0)] + [(4096,a) for a in range(0,360,15)]:
        shift = 20*complex(np.round(np.exp(1j*np.deg2rad(angle)), 14))
        grids = training if width==2048 else run(width,shift)
        baseline = grids["radial"][10]
        if shift==20 and baseline["contacts"] != sum(
                r["scores"]["full"]["contacts"] for r in motion["rows"] if r["width_px"]==width):
            raise ValueError("Archived slip count changed")
        rows.append(dict(width_px=width,angle_deg=angle,shift_xz_um=[shift.real,shift.imag],baseline=baseline,
                         selected={k:v[limits[k]] for k,v in grids.items()}))
    return dict(schema="daedalus.workcell_edge_direction.v1", calibration_sha256=PARENT,
                motion_sha256=MOTION,source_sha256=digest,training=training,rows=rows,
                scope="Raw edge median, 10 µm radial prerequisite. Zero withholds all. Four trays, "
                      "256 synthetic phases each. Same archived export throughout. Contacts count pins.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
