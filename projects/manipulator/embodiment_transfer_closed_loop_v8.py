"""Complete the nominal-wall riser conditions and summarize eight paired wall changes."""
import json

from .embodiment_transfer_closed_loop_extension import extend
from .embodiment_transfer_closed_loop_v5 import compare

PARENT_SHA = "a31fedb25afc4376ac3c7f05a1035c526969405171f3b7dd8b3be3460792a09a"


def summarize(report, *, upper=False):
    prefix = "upper_" if upper else ""
    delta = "upper_minus_nominal" if upper else "nominal_minus_lower"
    pairs = []
    for assignment in ("matched", "torque_only"):
        for phase, origin in ((0., "zero"), (.5, "half")):
            field = f"{prefix}{assignment}_{origin}_wall_comparison"
            for row in report[field]:
                pairs.append(dict(assignment=assignment, velocity_phase=phase, **row))
    expected = {(t, a, p) for t in ("inspection_riser-01","inspection_riser-02")
                for a in ("matched","torque_only") for p in (0.,.5)}
    if len(pairs) != len(expected) or {(r["task_id"],r["assignment"],r["velocity_phase"]) for r in pairs} != expected:
        raise ValueError("Expected eight distinct same-station and same-model-assignment pairs")
    changes = {}
    for metric in ("transfer_rms_m","peak_displacement_m","effective_margin_nm_rad"):
        observed = [(r[delta][metric],r) for r in pairs if r[delta][metric] is not None]
        bounds = {}
        for name, f in (("minimum", min), ("maximum", max)):
            value = f((v for v,_ in observed),default=None)
            bounds[name] = dict(value=value, witnesses=[{k:r[k] for k in ("task_id","assignment","velocity_phase")}
                                                       for v,r in observed if v==value])
        changes[metric] = dict(observed_pairs=len(observed),increases=sum(v>0 for v,_ in observed),
                               decreases=sum(v<0 for v,_ in observed),unchanged=sum(v==0 for v,_ in observed),**bounds)
    return {**report, f"{prefix}wall_delta_summary": {"pairs":len(pairs), delta:changes}}


def study():
    return summarize(compare(extend(8, PARENT_SHA), phase=.5, assignment="torque_only"))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
