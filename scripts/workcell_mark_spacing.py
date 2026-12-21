"""Compare exact image scale and assumed mark spacing on a fixed tray."""
import json

from scripts.workcell_mark_scale import calibrate, summarize, fixture, paired_errors, read

PARENT = "bfeaf74cd2baba2961fea2e9c5785ac859a678213a7e17abb8023ff7cf605ece"


def study():
    parent = json.loads(read("workcell-mark-scale-400.json", PARENT))
    geometry = fixture()
    nominal = parent["span_um"]
    cases = []
    for width in (2048,4096):
        for delta in (-140,-70,0,70,140):
            actual = nominal+delta
            phases, errors = paired_errors(width,2,actual)
            for estimate in (False,True):
                residual = calibrate(errors,nominal,parent["centre_um"],0,estimate,actual_span=actual)
                cases.append(dict(width_px=width, spacing_error_um=delta, estimate_scale=estimate,
                                  **summarize(residual, nominal, phases, geometry)))
    return dict(schema="daedalus.workcell_mark_spacing.v1", parent_sha256=PARENT,
                decisions_per_case=len(geometry[1])*len(phases), cases=cases,
                scope="Exact image scale. Perturb two marks symmetrically at fixed midpoint, "
                      "resample spots at actual spacing, retain nominal 140 mm in the estimator. "
                      "Source bores unchanged. Sampled scenarios only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
