"""Opposite spring-build transfer with stationary, independently quantized tare readings."""
import json
from decimal import Decimal

from . import embodiment_annular_tare_witness as witness
from . import embodiment_annular_tare_resolution as sensor

SOURCE = ("embodiment-annular-tare-witness-v1.json",
          "91ace3391f0289e2bd9fcc8e76b9448a9ecd3806eab2e24a2a9918e5a1ae0509")
FACTORS = [0.95, 1.05]
STEP = Decimal(".005")


def register(nominal):
    preload = Decimal(str(nominal[0])) * Decimal(str(FACTORS[0]))
    cells = sensor.partition(preload, STEP)
    estimates = sorted({cell["estimate_nm"] for cell in cells})
    if estimates != ["0.300", "0.305"]:
        raise ValueError("Unexpected calibration roster")
    return cells, estimates


def report(root=witness.io.ROOT):
    refs = (SOURCE, witness.drift.REPEAT, witness.drift.RESOLUTION,
            witness.route.prior.previous.returning.ARC, witness.repeat.returning.accounting.RETURN)
    source, old, res, ring, ret = [witness.io.read(root, *ref) for ref in refs]
    if (any(source["sources"][name] != digest for name, digest in refs[1:])
            or source["design"] != old["design"] or source["start_sha256"] != res["start_sha256"]
            or source["nominal_spring"] != old["nominal_spring"] or source["build_factors"] != [1.05, 0.95]):
        raise ValueError("Incompatible baseline")
    cells, estimates = register(old["nominal_spring"])
    sources = dict(refs)
    cases = {}
    for estimate in estimates:
        result, extra = witness.replay(old, res, ring, ret, FACTORS, float(estimate))
        sources.update(extra)
        cases[estimate] = result
    return dict(schema="daedalus.annular-tare-transfer.v1", sources=sources, design=source["design"],
                start_sha256=source["start_sha256"], nominal_spring=source["nominal_spring"],
                plant_factors=FACTORS, step_nm=str(STEP), bias_range_nm=["-.020", ".020"],
                stationary_bias_cells=cells, estimates_nm=estimates, cases=cases,
                all_pass=all(result["passed"] for result in cases.values()),
                arc_cap_m=source["arc_cap_m"], shoulder_rms_cap_nm=source["shoulder_rms_cap_nm"],
                limits=source["limits"], caps=source["caps"], payload_kg=ret["payload_kg"],
                scope="One simulated spring build on the registered task and shared start. Bias is fixed "
                      "between unloaded and loaded readings. Nominal stiffness is used by the controller.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
