"""Separate IK geometry from computed-torque geometry for a fixed actual short arm and command."""
import argparse
import itertools
import json
from core.assembly import forward_kinematics
from . import embodiment_short_length_calibration as calibration

SHA = "976a58cc66d2d9dba399fb4fc59c6ff936d82a99fe8c1b9a865ec0801d1af58d"
ORDER = tuple(itertools.product(("actual","nominal"),repeat=2))
factory = calibration.lengths.source.panel.prior


def contrasts(errors):
    if len(errors)!=4:
        raise ValueError("Four ordered geometry combinations required")
    if any(e is None for e in errors):
        return None
    aa,an,na,nn=errors
    return dict(planner_nominal_minus_actual_at_actual_controller_m=na-aa,
                planner_nominal_minus_actual_at_nominal_controller_m=nn-an,
                controller_nominal_minus_actual_at_actual_planner_m=an-aa,
                controller_nominal_minus_actual_at_nominal_planner_m=nn-na,
                interaction_m=(nn-an)-(na-aa))


def mixed(plant, controller, seed, endpoint, goal, protocol):
    rigid=calibration.replay(plant,controller,seed,endpoint,goal)
    beam=calibration.schedule.parent.beam.evaluate(plant,rigid,protocol["stress_limit_pa"],
                                                 protocol["tip_displacement_limit_m"])
    return dict(rigid=rigid,beam=beam)


def study(mismatch_path,schedule_path):
    load=calibration.lengths.factorial.load
    mismatch=load(mismatch_path,SHA)
    schedule=load(schedule_path,calibration.SHA)
    if (mismatch["schedule_sha256"]!=calibration.SHA or mismatch["frozen_policy_sha256"]!=schedule["model_sha256"]
            or mismatch["protocol"]!=schedule["protocol"]):
        raise ValueError("Incompatible experiment controls")
    protocol=mismatch["protocol"]
    seed=list(calibration.lengths.transfer.SEED)
    nominal=factory._changed_forearm_length(factory.build_arm(),-.02)
    nominal_sha=factory._digest(nominal.model_dump(mode="json"))
    if nominal_sha!=mismatch["ik_controller_design_sha256"]:
        raise ValueError("Unexpected nominal inverse-dynamics model")
    paired={(r["offset_m"],r["index"]):r for r in schedule["rows"]}
    output=[]
    for row in mismatch["rows"]:
        offset=row["offset_m"]
        goal=row["goal_m"]
        plant=calibration.lengths.candidate(nominal,offset)
        actual_sha=factory._digest(plant.model_dump(mode="json"))
        control=paired[offset,row["index"]]
        aa,nn=control["run_625ms"],row["result"]
        req=calibration.lengths.source.gate.adapter.make_request(forward_kinematics(plant,seed).tool_position().tolist(),goal)
        if (req!=row["request"] or control["request_sha256"]!=req["request_sha256"] or
                control["gate"]!=row["gate"] or actual_sha!=row["actual_design_sha256"] or
                control["design_sha256"]!=actual_sha or row["control_sha256"]!=(factory._digest(aa) if aa else None)):
            raise ValueError("Unpaired plant, request, command or run")
        if any(run and run["rigid"]["trace"][0]["q_rad"]!=seed for run in (aa,nn)):
            raise ValueError("Archived initial states disagree")
        ik=row["nominal_ik"]
        endpoints=dict(actual=aa["rigid"]["trace"][-1]["reference_q_rad"] if aa and aa["rigid"]["completed"] else None,
                       nominal=ik["q_rad"] if ik and ik["status"]=="converged" and ik["within_limits"] else None)
        command=row["gate"]["command_m"]
        if command is not None:
            for label,arm in (("actual",plant),("nominal",nominal)):
                check=factory.retarget(arm,seed,command,goal)
                expected=check["q_rad"] if check["status"]=="converged" and check["within_limits"] else None
                if endpoints[label]!=expected:
                    raise ValueError("Archived IK endpoint does not match verified seed")
        if offset==0 and (actual_sha!=nominal_sha or aa!=nn or endpoints["actual"]!=endpoints["nominal"]):
            raise ValueError("Zero-offset parity failed")
        cells=[]
        for planner,controller in ORDER:
            reused=(planner==controller or offset==0)
            run=None
            if reused:
                run=aa if planner=="actual" or offset==0 else nn
            elif endpoints[planner] is not None and row["gate"]["command_m"] is not None:
                run=mixed(plant,plant if controller=="actual" else nominal,seed,endpoints[planner],goal,protocol)
            beam=run["beam"] if run else None
            cells.append(dict(planner=planner,controller=controller,reused=reused,
                planner_sha256=actual_sha if planner=="actual" else nominal_sha,
                controller_sha256=actual_sha if controller=="actual" else nominal_sha,
                endpoint_q_rad=endpoints[planner],status=beam["status"] if beam else "unassessed",
                terminal_error_m=beam["terminal_error_m"] if beam else None,
                checks=beam["checks"] if beam else None,stop=beam["stop"] if beam else None,
                run_sha256=factory._digest(run) if run else None,new_run=None if reused else run))
        output.append(dict(offset_m=offset,index=row["index"],goal_m=goal,actual_plant_sha256=actual_sha,
                           request=req,gate=row["gate"],cells=cells,
                           contrasts=contrasts([c["terminal_error_m"] for c in cells])))
    return dict(schema="daedalus.short_length_factorial.v1",mismatch_sha256=SHA,schedule_sha256=calibration.SHA,
                frozen_policy_sha256=mismatch["frozen_policy_sha256"],protocol=dict(protocol,seed_q_rad=seed),
                inherited_protocol_seed_q_rad=protocol["seed_q_rad"],duration_s=.625,
                cell_order=ORDER,rows=output)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mismatch_report")
    parser.add_argument("schedule_report")
    args=parser.parse_args()
    print(json.dumps(study(args.mismatch_report,args.schedule_report),sort_keys=True,indent=2,allow_nan=False))
