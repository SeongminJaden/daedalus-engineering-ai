"""Replay selected inspection entries with the actual thinner section in the rollout model."""
import json
import numpy as np
from . import embodiment_development_wall_screen as screen

SOURCE = ("embodiment-development-wall-screen-v1.json",
          "d049b6b037dd80b4ae6a804851534d477ab4a151f8f08010db08f3e8af15e71c")
model = screen.prior.model


def load_match(row,dyn,ref,old_dyn,beam):
    """Require identical prescribed load inputs before reusing a section result."""
    keys=("q_rad","payload_kg","assumed_density_kg_m3","time_s","target_m","pair_id","policy_sha256","demo_sha256")
    return (all(row[k]==ref[k] for k in keys) and beam["source_row_id"]==ref["row_id"]
            and all(dyn[k]==old_dyn[k] for k in ("status","qd_rad_s","qdd_rad_s2"))
            and np.allclose(row["static_holding_torque_nm"],beam["gravity"]["torque_nm"],rtol=0,atol=1e-9)
            and ((dyn["dynamic_torque_nm"] is None and beam["effective"] is None)
                 or (dyn["dynamic_torque_nm"] is not None and beam["effective"] is not None
                     and np.allclose(dyn["dynamic_torque_nm"],beam["effective"]["torque_nm"],rtol=0,atol=1e-9))))


def study():
    read=screen.prior.geom.task.postures.prior.load
    walls=read(*SOURCE)
    registered=read(*screen.prior.geom.SOURCE)
    cases=[]
    for length,original in zip(walls["cases"],registered["cases"],strict=True):
        delta=length["forearm_change_m"]
        if length["source_run_id"]!=original["rollout"][0]["run_id"]:
            raise ValueError("Unexpected source rollout")
        for variant in length["walls"]:
            wall=variant["wall_mm"]
            base=screen.section_arm(model.build_arm(),(50,70,wall))
            rows=list(model.rollout_rows(model.DATA/"embodiment-policy-v1.json",model.DATA/"embodiment-demo-development-v1.json",
                       .05,expected_split="development",accelerations=(8.,)*6,reference_arm=base,length_changes=(delta,),
                       initial_q_rad=original["rollout"][0]["q_rad"]))
            dynamics=list(model.assess_motion(rows,(10.,)*6,reference_arm=base))
            if any(r["design_sha256"]!=variant["design_sha256"] for r in rows):
                raise ValueError("Changed section or length")
            if wall==4 and (rows!=original["rollout"] or dynamics!=original["dynamics"]):
                raise ValueError("Baseline reproduction failed")
            structure=[]
            for row,dyn in zip(rows,dynamics,strict=True):
                i=row["step"]
                matched=load_match(row,dyn,original["rollout"][i],original["dynamics"][i],variant["rows"][i])
                structure.append(dict(step=i,matched=bool(matched),wall_screen_row=variant["rows"][i] if matched else None))
            cases.append(dict(forearm_change_m=delta,wall_mm=wall,design_sha256=variant["design_sha256"],
                              reference_run_id=length["source_run_id"],selected_candidate_sha256=original["selected_candidate_sha256"],
                              status=rows[-1]["termination_reason"],tracking=model.scores(rows),rollout=rows,dynamics=dynamics,
                              matched_structure=structure))
    result=dict(schema="daedalus.inspection_wall_replay.v1",source_sha256=SOURCE[1],motion_sha256=screen.prior.geom.SOURCE[1],
                cases=cases,scope="Prescribed acceleration-limited kinematic feedback with common outer geometry. Torques computed on each changed arm; they do not drive the state integration. Prior beam response reused only for exact matching design, poses and derivative inputs with checked torque parity. No elastic feedback, controller retuning, hardware or structural allowable.")
    return dict(result,content_sha256=model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
