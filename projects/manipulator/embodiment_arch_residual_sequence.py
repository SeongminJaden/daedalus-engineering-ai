"""Verify first-leg parity and carry the selected arch start through three timed requests."""
import json
from . import embodiment_arch_residual_start_roster as roster

SHA="5fda28954f93742525e35a1b43ec065b27352a40e6a4f34644d39aae99b199ec"
ARCHIVE=roster.ARCHIVE.with_name("embodiment-arch-residual-sequence-v1.json")
prior=roster.prior


def verify(rows,first,points):
    if len(rows)!=3 or rows[0]!=first:
        raise ValueError("Initial leg differs from pinned execution")
    for i,row in enumerate(rows):
        if row["site"]!=i+1 or row["deadline_s"]!=(i+1)*.5 or row["goal_m"]!=points[i+1]:
            raise ValueError("Incompatible goal or clock")
        if not i:
            continue
        prev=rows[i-1]
        if prev["status"]!="passed":
            if row["status"]!="blocked_by_predecessor" or any(row[k] is not None for k in ("request","decision","ik","run")):
                raise ValueError("Successor executed after rejection")
        elif row["run"]:
            start=row["run"]["start"]
            if any(start[k]!=prev["run"]["final"][k] for k in ("q_rad","qd_rad_s","reference_q_rad")):
                raise ValueError("Handoff differs from achieved state or held reference")


def audit():
    pin=prior.source.pinned
    src=pin(roster.ARCHIVE,SHA)
    frozen=pin(prior.source.ARCHIVE,prior.SHA)
    selected,=[r for r in src["rows"] if r["name"]==src["selected"] and r["passes"]]
    arm=prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02)
    points=src["task"]["xyz_m"]
    model=frozen["model"]
    if (src["selected"]!=roster.seeds.select(src["rows"]) or src["task"]!=next(prior.source.bc.tasks("held_out"))
        or len(points)!=4 or src["design_sha256"]!=prior.source.bc._digest(arm.model_dump(mode="json"))
        or src["baseline_sha256"]!=prior.source.bc.CHECKPOINT_SHA or src["adapted_sha256"]!=prior.source.bc._digest(model)
        or src["sources"][prior.source.ARCHIVE.name]!=prior.SHA or src["limits"]!=prior.LIMITS or src["periods_per_leg"]!=16
        or (src["control_hz"],src["plant_hz"],src["payload_kg"],src["kp"],src["kd"])!=(32,256,.125,36,12)):
        raise ValueError("Start, task, model or simulation protocol mismatch")
    q=selected["ik"]["retarget_q_rad"]
    measure=prior.physics.schedule.stock_evaluator(arm)
    if measure(dict(tick=0,q_rad=q))["pairs"]!=selected["stock"]:
        raise ValueError("Invalid starting stock identity")
    branches={}
    for name in ("baseline","adapted"):
        rows=prior.branch(arm,model,name,points,q,measure)
        verify(rows,src["first_leg_only"][name][0],points)
        branches[name]=dict(rows=rows,sequence_pass=all(r["status"]=="passed" for r in rows))
    return dict(schema="daedalus.arch_residual_sequence.v1",sources={roster.ARCHIVE.name:SHA,prior.source.ARCHIVE.name:prior.SHA},
                **{k:src[k] for k in ("task","selected","design_sha256","baseline_sha256","adapted_sha256","limits","payload_kg",
                                      "control_hz","plant_hz","kp","kd","periods_per_leg")},
                initial_q_rad=q,initial_qd_rad_s=[0.]*6,initial_stock_sha256=prior.source.bc._digest(selected["stock"]),
                model_input="actual achieved base-frame TCP and next registered goal",branches=branches,preparation=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
