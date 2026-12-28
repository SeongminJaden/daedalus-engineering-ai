"""Apply a sealed annular indexing policy to two registered AK70 link lengths."""
import json
from collections import Counter

import numpy as np
from . import embodiment_connector_loaded_commission
from . import embodiment_ak70_label_arbor_lengths as arms
from . import embodiment_annular_waypoint_policy as policy

SOURCE=("embodiment-annular-waypoint-policy-v1.json","8da5c8fa478c9e5712200402c648cb2d1482d2d0bd9a0a4964d0835fae6e79af")
fmt=policy.fmt


def screen(rows,seed,endpoint):
    starts,results={},[]
    for row in rows:
        command=row["commands_m"]["conditioned"]
        r=dict(station=row["station"],direction=row["direction"],radius_m=row["radius_m"],
               status="policy_abstained" if row["geometry_eligible"] else "geometry_excluded",
               start_id=None,command_m=command,waypoint_m=None,target=None,dynamic_pass=None)
        results.append(r)
        if command is None:
            continue
        if not row["geometry_eligible"]:
            raise ValueError("Command issued after exclusion")
        origin=row["tool_m"]
        key=fmt.digest(origin)
        if key not in starts:
            starts[key]=endpoint(origin,seed)
        start=starts[key]
        r["start_id"]=key
        r["waypoint_m"]=np.add(origin,command).tolist()
        if start["status"]!="static_pass":
            r["status"]="blocked_start_"+start["status"]
            continue
        target=endpoint(r["waypoint_m"],start["ik"]["retarget_q_rad"])
        r.update(target=target,status=target["status"])
    return dict(start_witnesses=starts,requests=results,counts=dict(Counter(r["status"] for r in results)))


def report():
    evidence=fmt.read(fmt.ROOT,*SOURCE)
    model=evidence["models"]["conditioned"]
    if fmt.digest(model["body"])!=model["sha256"] or evidence["evaluation"]!=policy.TEST:
        raise ValueError("Changed policy or evaluation fixture")
    authored=policy.dataset(policy.TEST)
    for original,r in zip(authored,evidence["rows"],strict=True):
        if any(r[k]!=v for k,v in original.items()):
            raise ValueError("Changed geometric query")
        cmd=policy.predict(model,r["delta_m"],r["direction"]) if r["geometry_eligible"] else None
        if cmd!=r["commands_m"]["conditioned"]:
            raise ValueError("Changed frozen action")
    parent,short,nom=map(arms.io.pinned,(arms.short.control.SOURCE,arms.SHORT,arms.loaded.source.AK70))
    src,dowel=arms.loaded.enc.cam.seq.prior.replay.source,arms.loaded.enc.cam.seq.prior.static.dowel
    donor=arms.io.pinned(src.NOMINAL)
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    base=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nom["plan"]["section_mm"])
    changed,_,_=arms.short.intervention.design_pair(geo,bc,nom)
    plan=dict(sources=dict((SOURCE,arms.short.control.SOURCE,arms.SHORT,arms.loaded.source.AK70,src.NOMINAL)),
              policy_sha256=model["sha256"],fixture_sha256=fmt.digest(evidence["evaluation"]),
              payload_kg=.110,station_tolerance_m=.0001,ik_iterations_per_seed=70,ik_output_limits_nm=[4.]*6,
              caps=donor["caps"],limits=donor["limits"],
              rule="Start IK uses own archived release as numerical seed. Only static-passing starts seed endpoint IK. "
                   "Use every registered request, retain support abstentions, no seed alternatives.")
    seal=fmt.digest(plan)
    cases={}
    for name,arm,doc in (("145.462_mm",base,parent),("125.462_mm",changed,short)):
        p=doc["plan"]
        state=arms.release(doc)
        props=geo.properties(arm)
        if (p["design"]["arm_sha256"]!=props["design_sha256"] or p["payload_kg"]!=plan["payload_kg"]
                or p["caps"]!=plan["caps"] or p["limits"]!=plan["limits"]):
            raise ValueError("Changed registered arm or constraints")
        stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        def endpoint(xyz,seed):
            ik=bc.solve_position(arm,xyz,seed,plan["station_tolerance_m"],plan["ik_output_limits_nm"],70,2700.)
            static=None
            status="ik_failed"
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                static=dowel.endpoint(arm,props,stock,ik["retarget_q_rad"],xyz,p["design"]["mass_kg"],
                                      dict(donor,payload_kg=plan["payload_kg"]))
                status="static_pass" if static["eligible"] else "static_failed"
            return dict(world_xyz_m=xyz,status=status,ik=ik,static=static)
        cases[name]=dict(seed_release_sha256=fmt.digest(state),design=p["design"],**screen(evidence["rows"],state["q_rad"],endpoint))
    return dict(schema="daedalus.annular_design_screen.v1",plan=plan,plan_sha256=seal,cases=cases,
                scope="Previously scored held-out synthetic index plate; two previously commissioned arms at 110 g. "
                      "Prescribed point stations, position-only IK and stationary loads. No transition from release, "
                      "indexing trajectory, fixture collision, orientation, dynamics or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
