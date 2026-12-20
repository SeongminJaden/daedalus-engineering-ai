"""Exploratory support resizing on previously scored inspection-riser trajectories."""
from fractions import Fraction
import json
import math

from .embodiment_development_support_rating import evidence, rounded, size
from .embodiment_transfer_closed_loop_extension import runner, validate

RISER = "embodiment-transfer-closed-loop-v12.json"
RISER_SHA = "4e8bd8a0bab764833412d9a46a78e405a7c2c5883336b8e8b4918e28344de30e"
PANEL = "embodiment-development-support-rating-v1.json"
PANEL_SHA = "a69fcda3905254ef63d083af780a6cdb49b3674ad012d8ca949fd4e5a6988d66"


def classify(row, rating, limits):
    """Check both endpoints of the installed stiffness interval at a nominal rating."""
    retained = 1-Fraction(str(limits["loss_fraction"]))
    low = row["lower_nm_rad"]
    high = row["upper_nm_rad"]
    witness = row["upper_is_witness"]
    if low is None or (witness and high is None):
        return "unassessed"
    if Fraction(rating)*retained-Fraction(low) < limits["required_margin_nm_rad"]:
        return "insufficient_lower_margin"
    if high is not None and rating>high:
        return "unassessed_above_witness" if witness else "exceeds_upper_bound"
    return "verified"


def check(rows,rating,limits):
    verdicts=[classify(row,rating,limits) for row in rows]
    residual = Fraction(rating)*(1-Fraction(str(limits["loss_fraction"])))-limits["required_margin_nm_rad"]
    residual -= max(Fraction(row["lower_nm_rad"]) for row in rows)
    return dict(nominal_nm_rad=rating,worst_effective_margin_after_reserve_nm_rad=rounded(residual,False),all_verified=all(v=="verified" for v in verdicts),
                counts={k:verdicts.count(k) for k in sorted(set(verdicts))})


def study():
    source=evidence.ref.frozen(RISER,RISER_SHA)
    panel=evidence.ref.frozen(PANEL,PANEL_SHA)
    manifest,protocol=runner.cmds.qualification.assets()
    validate(manifest,protocol,source,len(protocol["evaluation_cells_per_target"]))
    limits=protocol["limits"]
    if panel["limits"]!=limits or source["executed_cases"]!=24:
        raise ValueError("Incompatible support requirements or missing trials")
    rows=[]
    for case in source["cases"]:
        support=case["trial"]["support"]
        if not support or case["trial"]["sample_count"]!=768:
            raise ValueError("Missing sampled stiffness evidence")
        key={"task_id":case["task_id"],**case["condition"]}
        rows.append(dict(condition=key,lower_nm_rad=support["lower_nm_rad"],upper_nm_rad=support["upper_or_witness_nm_rad"],
                         upper_is_witness=support["upper_is_witness"],frozen_status=case["status"],
                         frozen_failure_reasons=case["failure_reasons"]))
    if any(row["upper_is_witness"] for row in rows):
        raise ValueError("Exact interval sizing requires upper endpoints or verified unbounded intervals")
    threshold=size(rows,limits)
    nominal=threshold["minimum_nominal_nm_rad"]
    alternate=check(rows,math.ceil(nominal),limits) if nominal is not None else None
    cap=limits["nominal_nm_rad"]
    return dict(schema="daedalus.riser_support_redesign.v1",use="exploratory_reuse_of_scored_transfer_targets",
                sources={RISER:RISER_SHA,PANEL:PANEL_SHA,**source["source_sha256"]},limits=limits,rows=rows,
                minimum_riser_rating=threshold,minimum_panel_rating_on_risers=check(rows,panel["all_conditions"]["minimum_nominal_nm_rad"],limits),
                frozen_panel_rating_on_risers=check(rows,cap,limits),alternative_whole_unit_rating=alternate,
                feasible_with_frozen_rating_as_cap=nominal is not None and nominal<=cap,
                nominal_increase_over_frozen_nm_rad=nominal-cap if nominal is not None else None,
                scope="Archive-only inverse sizing of sampled structural displacement with 10% loss and an effective "
                      "reserve. The frozen nominal rating is the cap for the unchanged design comparison. The alternative "
                      "requires relaxing it. Scored targets have informed redesign. Independent evaluation requires "
                      "a new task lineage and mechanically verified support properties.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
