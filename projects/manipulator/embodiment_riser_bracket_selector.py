"""Query six archived riser traces with explicit endpoint precision requirements."""
import argparse
import json
import math

from . import embodiment_riser_bracket_fixed_geometry as fixed

PARENT = "embodiment-riser-bracket-fixed-geometry-v1.json"
PARENT_SHA = "320b7c3c2897d2d628ccb583c11b7d98ae4fe9f5db3b3cd7089056a9370afeaa"
OBJECTIVES = {"tracking":"tracking_rms_m","deflection":"peak_displacement_m"}


def roster():
    fixture = fixed.wall.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    latest = fixture.load(PARENT,PARENT_SHA)
    earlier = fixture.load(fixed.PARENT,latest["parent_sha256"])
    if latest["limits"] != earlier["limits"] or latest["command_sha256"] != earlier["command_sha256"]:
        raise ValueError("Different frozen command or limits")
    records = {}
    for candidate in (*latest["designs"],*earlier["designs"]):
        row = {k:candidate[k] for k in ("design","model_walls_mm","forearm_mass_kg","eligible","failure_reasons","phase_cases")}
        key = row["design"]
        if key in records and records[key] != row:
            raise ValueError("Inconsistent shared design evidence")
        records[key]=row
    poses = [r["pose_sha256"] for d in records.values() for r in d["phase_cases"]]
    if len(records)!=3 or len(poses)!=6 or len(set(poses))!=6:
        raise ValueError("Expected three designs and six unique trajectories")
    return latest, list(records.values())


def query(designs, position_um, orientation_mrad, *, objective="tracking"):
    if any(not math.isfinite(v) or v<0 for v in (position_um,orientation_mrad)) or objective not in OBJECTIVES:
        raise ValueError("Expected nonnegative finite endpoint bounds and a supported objective")
    metric = OBJECTIVES[objective]
    candidates = []
    for d in designs:
        reasons = list(d["failure_reasons"])
        if not d["eligible"]:
            reasons.append("archived_ineligible")
        cases = d["phase_cases"]
        complete = len(cases)==2 and {c["velocity_phase"] for c in cases}=={0.,.5}
        metrics = (("position_um","terminal_position_m",1e6),("orientation_mrad","terminal_angle_rad",1e3),
                   ("objective",metric,1.))
        worst = {}
        if complete:
            for label,key,scale in metrics:
                values = [c.get(key) for c in cases]
                if any(v is None or not math.isfinite(v) or v<0 for v in values):
                    reasons.append("unassessed_"+key)
                    continue
                value = max(values)
                worst[label]=dict(value=value*scale,velocity_origins=[c["velocity_phase"] for c in cases if c[key]==value])
        else:
            reasons.append("incomplete_origin_pair")
        margins={}
        for key,limit in (("position_um",position_um),("orientation_mrad",orientation_mrad)):
            margins[key]=limit-worst[key]["value"] if key in worst else None
            if margins[key] is not None and margins[key]<0:
                reasons.append(key+"_exceeds_limit")
        candidates.append(dict(design=d["design"],qualifies=not reasons,failure_reasons=reasons,worst=worst,
                               precision_headroom=margins))
    valid = [r for r in candidates if r["qualifies"]]
    best=min((r["worst"]["objective"]["value"] for r in valid),default=None)
    return dict(position_limit_um=position_um,orientation_limit_mrad=orientation_mrad,minimize=metric,
                status="feasible" if valid else "infeasible",best_value=best,
                selected=[r["design"] for r in valid if r["worst"]["objective"]["value"]==best],candidates=candidates)


def study():
    parent, designs = roster()
    return dict(schema="daedalus.riser_bracket_selector.v1",parent_sha256=PARENT_SHA,
                paired_design_archive_sha256=parent["parent_sha256"],command_sha256=parent["command_sha256"],
                archived_limits=parent["limits"],designs=designs,examples=[
                    query(designs,500.,7.),query(designs,500.,7.,objective="deflection"),
                    query(designs,100.,1.),query(designs,50.,1.)],
                scope="Minimize worst observed tracking RMS or deflection after both origins meet both inclusive "
                      "endpoint limits and archived feasibility constraints. Retain tied best scores. One synthetic path.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--position-um",type=float)
    parser.add_argument("--orientation-mrad",type=float)
    parser.add_argument("--minimize",choices=OBJECTIVES)
    args=parser.parse_args()
    if args.position_um is None and args.orientation_mrad is None and args.minimize is None:
        result=study()
    else:
        if args.position_um is None or args.orientation_mrad is None:
            parser.error("Supply both endpoint bounds")
        try:
            result=query(roster()[1],args.position_um,args.orientation_mrad,objective=args.minimize or "tracking")
        except ValueError as exc:
            parser.error(str(exc))
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
