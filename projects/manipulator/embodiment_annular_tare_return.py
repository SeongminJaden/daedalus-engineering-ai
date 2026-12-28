"""Return each finite-tare spring case from its own achieved fourth indexing knot."""
import json
import math
from types import SimpleNamespace

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_tare_route as route
from . import embodiment_annular_return_duty as accounting

io,arc=route.io,route.arc
SOURCE=("embodiment-annular-tare-route-v1.json",
        "5d4ada41b9d40220b39312899be84bbf535ad5155507b20bbeb2ab7799fe7c15")


def qualified_start(candidate, prefix, station, refs):
    if not candidate["full_index_pass"]:
        return None
    rows=prefix["segments"]+candidate["suffix"]
    if (len(rows)!=4 or candidate["observed_ticks"]!=64 or not candidate["full_index_shoulder_rms_pass"]
            or candidate["reused_prefix_trace_sha256"]!=[r["run"]["trace_sha256"] for r in rows[:2]]):
        raise ValueError("Inconsistent qualified index")
    state=station
    for i,(row,ref) in enumerate(zip(rows,refs,strict=True)):
        run=row["run"]
        if (row["status"]!="passed" or not row["sampled_arc_pass"] or not all(row["checks"].values())
                or run["source_reference_sha256"]!=ref or run["trace"][-1]["tick"]!=16):
            raise ValueError("Different index gates or reference")
        arc.arms.loaded.enc.comparison.verify_trace(run,state)
        state=accounting.state(run["trace"][-1])
        if i==1 and state!=candidate["achieved_second_end"]:
            raise ValueError("Different prefix handoff")
    if state!=candidate["terminal"]:
        raise ValueError("Different terminal state")
    return state


def report(root=io.ROOT):
    refs=(SOURCE,route.SOURCE,accounting.RETURN,route.prior.tare.SOURCE)
    doc,res,old,bias=[io.read(root,*r) for r in refs]
    p=bias["plan"]
    design=doc["design"]
    donor=old["cases"]["145.462_mm"]
    if (any(doc["sources"][n]!=h for n,h in (refs[1],refs[3])) or route.estimates(res)!=doc["estimates_nm"]
            or design!=donor["design"] or io.digest(donor["station_release"])!=doc["start_sha256"]
            or p["payload_kg"]!=old["payload_kg"] or doc["limits"]!=old["limits"]
            or doc["task_caps"]!=old["caps"] or doc["build_factors"]!=res["build_factors"]):
        raise ValueError("Incompatible return protocol")
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    if geo.properties(arm)["design_sha256"]!=design["arm_sha256"] or prep["limits"]!=old["limits"]:
        raise ValueError("Changed return arm or limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plant=route.prior.previous.Spring(*p["nominal_spring"],*doc["build_factors"])
    cases={}
    for key,case in doc["cases"].items():
        start=qualified_start(case,res["executions"][key],donor["station_release"],doc["reference_sha256"])
        if start is None:
            cases[key]=dict(status="blocked_index",run=None)
            continue
        hook=SimpleNamespace(nominal=lambda q:float(key)-plant.stiffness*q,actual=plant.actual)
        run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,start,donor["target_q_rad"],
                old["goal_m"],old["ticks"],design["inertia_kg_m2"],prep,mass=old["payload_kg"],shoulder_spring=hook)
        enc.comparison.verify_trace(run,start)
        checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        caps=doc["task_caps"]
        checks.update(mass=design["mass_kg"]<=caps["mass_kg"],torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=caps["stress_pa"])
        completed=checks["completed"]
        end=accounting.state(run["trace"][-1])
        if set(checks)!=arms.loaded.choice.panel.GATES or (completed and
                (run["trace"][-1]["tick"]!=64 or run["source_reference_sha256"]!=donor["run"]["source_reference_sha256"])):
            raise ValueError("Return clock or reference mismatch")
        ret_rms=None
        combined=None
        if completed:
            motor=[r["command"]["applied_nm"] for r in run["trace"][:-1]]
            ret_rms=[math.sqrt(math.fsum(t*t for t in axis)/64) for axis in zip(*motor,strict=True)]
            combined=[math.sqrt((a*a+b*b)/2) for a,b in zip(case["observed_rms_nm"],ret_rms,strict=True)]
        limit=doc["shoulder_rms_cap_nm"]
        cases[key]=dict(status="passed" if all(checks.values()) and ret_rms[1]<=limit else "failed",
                physical_checks=checks,predecessor_trace_sha256=case["suffix"][-1]["run"]["trace_sha256"],
                start=start,run=run,return_rms_nm=ret_rms,return_shoulder_rms_pass=ret_rms[1]<=limit if completed else None,
                index_and_return_rms_nm=combined,combined_shoulder_rms_pass=combined[1]<=limit if completed else None,
                endpoint_error_m=run["trace"][-1]["error_m"] if completed else None,terminal=end if completed else None,
                original_station_state_reproduced=end==donor["station_release"] if completed else None)
    return dict(schema="daedalus.annular-tare-return.v1",sources=dict((*refs,arms.loaded.source.AK70,src.parent.PREP)),
                design=design,build_factors=doc["build_factors"],nominal_spring=p["nominal_spring"],
                estimates_nm=doc["estimates_nm"],goal_m=old["goal_m"],ticks=old["ticks"],payload_kg=old["payload_kg"],
                task_caps=doc["task_caps"],shoulder_rms_cap_nm=doc["shoulder_rms_cap_nm"],
                reference_sha256=donor["run"]["source_reference_sha256"],cases=cases,
                scope="Direct return to the registered station reference. No reverse-arc requirement. "
                      "Equal-duration index and return give four seconds of combined duty, excluding setup. "
                      "No subsequent index, sensor drift, hardware or thermal assessment.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
