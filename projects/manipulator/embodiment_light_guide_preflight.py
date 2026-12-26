"""Seal a new ordered fixture and evaluate its first frozen-policy query without dynamics."""
import math
from . import embodiment_drive_caller_choice as caller

RECEIPT=("embodiment-drive-caller-choice-v1.json","f512bd12ef9d189b54da457b1e61dc7f459e79c19bd87f57b1c6708446b3eea5")
BAYONET=("embodiment-bayonet-socket-transfer-v1.json","57ed4bd0fc0fc5737c9eb2f5fa38c64ce052fa11315af3e09c286ec9392c16c1")
TASK=dict(family="light_guide_entry_and_witness",goals_mm=[[462,187,41],[452,198,35]],
          frame="base",payload_kg=.125,control_hz=32,plant_hz=256,deadlines_s=[.5,1.],
          role="new authored synthetic task; already-used commissioning state",context="light_mass")


def audit():
    from . import embodiment_bayonet_socket_transfer as sim
    from core.assembly import forward_kinematics
    import numpy as np
    data=caller.boundary.dataset
    receipt=data.pinned(RECEIPT)
    if data.digest(receipt["body"])!=receipt["sha256"]:
        raise ValueError("Changed choice seal")
    choice=receipt["body"]["decisions"][TASK["context"]]
    key=choice["chosen"]
    if key is None or key.split("/")[-1]!="adapted" or choice["candidate_scores"][key]["status"]!="eligible":
        raise ValueError("No observed eligible adapted choice")
    drive=key.split("/")[0]
    seal=data.digest([TASK,RECEIPT,choice,BAYONET])
    old=data.pinned(BAYONET)
    _,_,matched,trained,face=sim.focus.gasket.sealed_inputs()
    pin=sim.source.radial.previous.pinned
    docs={n:pin(sim.ARCHIVE.with_name(n),sha) for n,sha in face["sources"].items()}
    history=[pin(sim.development.collar.experiment.ARCHIVE,sim.development.collar.RESULT_SHA),
             pin(sim.focus.ARCHIVE,sim.history.FOCUS_SHA),
             pin(sim.focus.gasket.ARCHIVE,sim.focus.pooled.gasket.RESULT_SHA)]
    extra=[{"goal_m":g} for doc in docs.values() for g in doc.get("goals",[]) if sim.axis.edge.coordinates(g)]
    bank=sim.axis.edge.exclusions([*docs.values(),extra,matched,trained,face,*history])
    if sim.source.digest(bank)!=old["exclusions_sha256"]:
        raise ValueError("Historical exclusion bank mismatch")
    added=sim.axis.edge.exclusions([old])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,added,strict=True)]
    case=old["task"]["cases"][drive]
    identity=case["identity"]
    entry=case["modes"]["adapted"]["legs"][0]
    start=entry["start"]
    bc=sim.source.radial.bc
    arm=sim.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.5))
    tool=forward_kinematics(arm,start["q_rad"]).tool_position().tolist()
    if (tool!=entry["outcome"]["request"]["tool_xyz"] or sim.source.digest(start)!=identity["start_sha256"] or
        identity["arm_sha256"]!=sim.source.transfer.wall.properties(arm)["design_sha256"] or
        identity["policy_sha256"]!=sim.source.digest(trained["model"]) or
        any(TASK[k]!=old["protocol"][k] for k in ("frame","payload_kg","control_hz","plant_hz","deadlines_s"))):
        raise ValueError("Different commissioning, policy or physical protocol")
    goals=[[v/1000 for v in row] for row in TASK["goals_mm"]]
    if len(goals)!=2 or goals[0]==goals[1]:
        raise ValueError("Expected two distinct ordered goals")
    checks=[]
    for g in goals:
        checks.append(dict(nearest_historical_goal_m=min(math.dist(g,v) for v in bank[0]),
                           nearest_cube_training_goal_m=min(math.dist(g,r["goal_m"]) for r in trained["train_rows"])))
    delta=np.subtract(goals[0],tool)
    nearest=float(min(math.dist(delta,p) for p in bank[1]))
    train_gap=min(math.dist(delta,r["delta_m"]) for r in trained["train_rows"])
    action=ik=None
    if any(c["nearest_historical_goal_m"]<=math.sqrt(3)*1e-12 or
           c["nearest_cube_training_goal_m"]<sim.cube.SPACING_M for c in checks):
        status="excluded_goal"
    else:
        try:
            sim.axis.edge.reject_overlap(goals[0],tool,bank)
            sim.cube.separation(trained["train_rows"],goals[0],delta)
        except ValueError:
            status="excluded_entry_request"
        else:
            radial=docs[sim.source.radial.ARCHIVE.name]["model"]
            earlier=docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
            decision=sim.axis.learned.adapter.infer(radial,earlier,tool,goals[0])
            decision=sim.axis.learned.infer(decision,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goals[0])
            axial=sim.axis.learned.infer(decision,docs[sim.axis.ARCHIVE.name]["model"],tool,goals[0])
            if axial is not decision and axial["command_m"] is not None:
                axial=dict(axial,branch="axis_augmented_linear")
            action=sim.cube.extend(axial,trained["model"],tool,goals[0])
            status="abstained"
            if action["command_m"] is not None:
                ik=bc.solve_position(arm,action["command_m"],start["q_rad"],.0001,[4.]*6,70,2700.)
                status="entry_ik_reached" if ik["within_joint_limits"] and ik["position_status"]=="reached" else "entry_ik_failed"
    return dict(schema="daedalus.light_guide_preflight.v1",protocol=TASK,prequery_seal_sha256=seal,
                sources=dict([RECEIPT,BAYONET]),candidate=key,caps=choice["caps"],identity=identity,tool_start_m=tool,
                bank_sha256=sim.source.digest(bank),goal_checks=checks,nearest_entry_history_delta_m=nearest,
                nearest_entry_cube_training_delta_m=train_gap,entry=dict(status=status,decision=action,ik=ik,physical=None),
                witness=dict(status="requires_achieved_first_handoff" if status=="entry_ik_reached" else "blocked_by_entry",
                             decision=None,physical=None),
                scope="Geometry and entry policy/IK preflight only. Shared commissioned joint seed; no new plant or optical measurements.")


if __name__=="__main__":
    print(caller.boundary.dataset.io.prior.encoded(audit()),end="")
