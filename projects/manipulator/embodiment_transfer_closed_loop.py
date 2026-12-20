"""Verify the frozen command adapter, then replay the first registered cell on each riser."""
from concurrent.futures import ProcessPoolExecutor
import json
import sys

from . import embodiment_transfer_commands as cmds
from . import embodiment_intermediate_wall as pilot
from . import embodiment_wall_profile_supplement as evidence
from .embodiment_fixture_slope_tracking import inputs as development_inputs

COMMANDS = "embodiment-transfer-commands-v1.json"
COMMANDS_SHA = "42ff5106cb7c2f56aa5791c4ca7b80ea6285ab0fb7c6bbb23726e4f8f53779fc"
SCHEDULE = "embodiment-wall-profile-schedule-v1.json"
DEV_IK = "embodiment-fixture-ik-v1.json"
fixture=cmds.fixture


def adapter(model,task,design,command):
    if command["status"] != "pass" or fixture.digest({k:v for k,v in task.items() if k!="task_sha256"}) != task["task_sha256"]:
        raise ValueError("Expected qualified frozen command and verified task")
    return dict(model=model,task=task,design=design,command=command,
                feed=dict(task_sha256=task["task_sha256"],design_sha256=design["design_sha256"],command_ik=command["command_ik"]))


def run(command_input, protocol, cell_index=0):
    cells=protocol["evaluation_cells_per_target"]
    if type(cell_index) is not int or not 0<=cell_index<len(cells):
        raise ValueError("Unsupported registered cell")
    cell=cells[cell_index]
    wall=cell["physical_wall_mm"]
    indicated=cell["predictor_and_estimator_wall_mm"]
    assignment=cell["assignment"]
    if (cell["torque_wall_mm"]!=wall or assignment not in ("matched","torque_only")
            or indicated!=(wall if assignment=="matched" else round(wall-.02,2))):
        raise ValueError("Frozen model dimensions mismatch")
    geometry=dict(indicated_mm=indicated,torque_matches_physical=True) if assignment=="torque_only" else {}
    f=protocol["controller"]["cumulative_adoption_fractions"]
    task=command_input["task"]
    return pilot.simulate(len(f),wall_mm=cell["physical_wall_mm"],adoption_fractions=f,task_id=task["task_id"],
                          task_sha256=task["task_sha256"],velocity_phase=cell["velocity_phase"],command_input=command_input,**geometry)


def parity(protocol):
    base=evidence.single.checkpoint()
    source=fixture.load(SCHEDULE,base["sources"][SCHEDULE])
    old,=(c["trial"] for c in source["cases"] if c["assignment"]=="matched" and c["velocity_phase"]==0)
    arm,task,design=development_inputs("candidate",source["task_id"])
    feed=fixture.load(cmds.FEED,protocol["source_sha256"][cmds.FEED])
    archive=fixture.load(DEV_IK,feed["ik_sha256"])
    path,=(p for p in archive["tasks"] if p["task_sha256"]==task["task_sha256"])
    nominal,=(d for d in path["designs"] if d["design_sha256"]==design["design_sha256"])
    command=cmds.command(arm,dict(path,waypoints=nominal["waypoints"],kinematic_pass=True),protocol,protocol["scoring"])
    got=run(adapter(arm,task,design,command),protocol)
    return parity_summary(old,got,source["task_id"],base["sources"][SCHEDULE])


def parity_summary(old,got,task_id,sha):
    # Canonicalize runtime tuples exactly as the archive writer does.
    got=json.loads(json.dumps(got,allow_nan=False))
    changed=sorted(k for k in set(old)|set(got) if k not in old or k not in got
                   or fixture.digest(old[k])!=fixture.digest(got[k]))
    result=dict(task_id=task_id,source_sha256=sha,
                complete_value_parity=got==old, archived_trial_sha256=fixture.digest(old),
                live_replay_sha256=fixture.digest(got), canonical_digest_match=fixture.digest(got)==fixture.digest(old),
                comparison_method="Direct complete JSON-normalized live replay comparison", sample_count=got["sample_count"],prefix_sha256=got["prefix_sha256"])
    if changed:
        result.update(replay_trial_sha256=fixture.digest(got),differing_fields=changed,
                      archived_prefix_sha256=old["prefix_sha256"],
                      archived_summary=old,replayed_summary=got)
    return result


def riser(task_id, *, cell_index=0):
    manifest,protocol=cmds.qualification.assets()
    commands=fixture.load(COMMANDS,COMMANDS_SHA)
    task,=(t for t in manifest["tasks"] if t["task_id"]==task_id)
    record,=(s for s in commands["stations"] if s["task_sha256"]==task["task_sha256"])
    cell=protocol["evaluation_cells_per_target"][cell_index]
    condition,=(c for c in record["conditions"] if all(c[k]==v for k,v in cell.items()))
    if condition["status"]!="eligible":
        return dict(task_id=task_id,task_sha256=task["task_sha256"],condition=cell,status="excluded",reason=condition["reason"])
    _,design,arm=next(t for t in cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=protocol["embodiment"]["reference_candidate_sha256"]:
        raise ValueError("Frozen arm mismatch")
    trial=run(adapter(arm,task,design,record["command"]),protocol,cell_index)
    control=fixture.load(evidence.CONTROL,protocol["source_sha256"][evidence.CONTROL])
    error_um=round(1000*(cell["predictor_and_estimator_wall_mm"]-cell["physical_wall_mm"]))
    score=evidence.cell(error_um,trial,control)
    failures=list(score["failure_reasons"])
    if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
        failures.append("unassessed_payload_estimate")
    return dict(task_id=task_id,task_sha256=task["task_sha256"],condition=cell,trial=trial,
                status="fail" if failures else "pass",failure_reasons=failures)


def report(manifest,protocol,verified,cases):
    roster=[]
    for task in manifest["tasks"]:
        for cell in protocol["evaluation_cells_per_target"]:
            status=next((r["status"] for r in cases if r["task_id"]==task["task_id"] and r["condition"]==cell),"unexecuted")
            roster.append(dict(task_id=task["task_id"],**cell,status=status))
    return dict(schema="daedalus.transfer_closed_loop.v1",split="reserved",source_sha256={COMMANDS:COMMANDS_SHA,
                fixture.PROTOCOL:fixture.PROTOCOL_SHA, cmds.qualification.MANIFEST:cmds.qualification.MANIFEST_SHA},
                development_parity=verified,cases=cases,roster=roster,assigned_cases=len(roster),
                executed_cases=sum(r["status"] in ("pass","fail") for r in roster),scope="Frozen rigid closed-loop "
                "simulation and sampled one-way structural estimates on two preregistered conditions.")


def after_parity(manifest,protocol,verified):
    if not verified["complete_value_parity"] or verified.get("canonical_digest_match") is False:
        return report(manifest,protocol,verified,[])
    print("Archived development trial reproduced. Starting two reserved simulations.",file=sys.stderr,flush=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(riser,[t["task_id"] for t in manifest["tasks"]]))
    return report(manifest,protocol,verified,cases)


def study():
    manifest,protocol=cmds.qualification.assets()
    return after_parity(manifest,protocol,parity(protocol))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
