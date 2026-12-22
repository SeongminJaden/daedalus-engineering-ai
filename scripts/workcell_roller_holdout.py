"""Hold out both sides of one axial section when fitting roller height."""
from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_pairs as prior

PARENT = "b51525f5987ce5e7a90e5a929cc463454f1b1cdeebc6d287bc17699cadcaae26"


def evaluate(stations, values):
    values = np.asarray(values, dtype=float)
    if (len(set(stations)) != len(stations) or len(stations) < 2
            or values.shape != (len(stations), 2) or not np.isfinite(values).all()):
        raise ValueError("Expected paired sides at distinct stations")
    for i, station in enumerate(stations):
        train = np.delete(values, i, axis=0)
        correction = float((train.max()+train.min())/2)
        yield dict(axial_mm=station, subtract_mm=correction,
                   raw_mm=values[i].tolist(), residual_mm=(values[i]-correction).tolist())


def study():
    raw = (prior.ROOT / "workcell-roller-pairs-v1.json").read_bytes()
    source = (prior.ROOT / "workcell-roller-axial-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT or sha256(source).hexdigest() != prior.PARENT:
        raise ValueError("Changed axial evidence")
    doc = json.loads(source)
    inward = doc["offsets_mm"].index(-1.)
    index = {(r["roller"], r["axial_mm"], r["center_mm"]): r["shifts_mm"][inward]
             for r in doc["cases"]}
    stations = sorted({k[1] for k in index})
    rows = []
    for control in json.loads(raw)["controls"]:
        roller = control["roller"]
        values = np.array([[index[roller,z,s] for s in (-4,4)] for z in stations])
        if abs(np.ptp(values)/2-control["residual_mm"]) > 1e-10:
            raise ValueError("Changed full fit")
        rows.append(dict(roller=roller, folds=list(evaluate(stations,values))))
    return dict(schema="daedalus.roller_holdout.v1", parent_sha256=PARENT, cases=rows,
                scope="WEB 400. Fixed 1 mm inward displacement. Paired sides ordered -4,+4 mm. "
                "Each fold subtracts the midrange of the other eight stations on that roller. "
                "Axial holdout only. No independent scene or physical calibration.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
