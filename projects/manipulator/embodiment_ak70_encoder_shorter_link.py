"""One more 20 mm forearm reduction, re-solving the archived 110 g encoder command."""
import json
import math
from . import embodiment_ak70_encoder_postures as control

POSTURES = ("embodiment-ak70-encoder-postures-v1.json",
            "f461737b52c0c1213643dea9e05f395ab06c68d4db106eed73ce68219d952974")
DELTA_M = -.020


def design_pair(geo, bc, nominal):
    current = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.020),nominal["plan"]["section_mm"])
    candidate = bc._changed_forearm_length(current,DELTA_M)
    a,b = map(geo.properties,(current,candidate))
    drive = nominal["catalog_parts"]["candidate"]
    def wrist_offset(arm):
        return arm.joint("j4_wrist_roll").origin_transform()[0,3]
    if (a!=nominal["properties"] or a["design_sha256"]==b["design_sha256"]
            or not math.isclose(wrist_offset(candidate)-wrist_offset(current),DELTA_M)
            or not math.isclose(b["beam"]["length_m"]-a["beam"]["length_m"],DELTA_M)
            or a["beam"]["section"]!=b["beam"]["section"] or a["beam"]["material_id"]!=b["beam"]["material_id"]
            or drive["id"]!=nominal["plan"]["design"]["drive"]
            or not math.isclose(a["beam"]["mass_kg"]+drive["mass_kg"],nominal["plan"]["design"]["mass_kg"])):
        raise ValueError("Changed design lineage or dimensions")
    return candidate,b,drive["mass_kg"]+b["beam"]["mass_kg"]


def report():
    io = control.io
    baseline,loaded,nominal = map(io.pinned,(POSTURES,control.SOURCE,control.loaded.source.AK70))
    p = baseline["plan"]
    release = control.handoff(loaded)
    donor_ref = control.loaded.enc.cam.seq.prior.replay.source.NOMINAL
    donor = io.pinned(donor_ref)
    if (io.digest(p)!=baseline["plan_sha256"] or p["release_sha256"]!=io.digest(release)
            or p["source"] != dict((control.SOURCE,control.loaded.source.AK70,donor_ref))):
        raise ValueError("Invalid baseline linkage")
    if (p["command_m"]!=loaded["tasks"]["encoder"]["command_m"] or p["design"]!=nominal["plan"]["design"]
            or p["goal_m"]!=loaded["plan"]["goals_m"]["encoder"] or p["caps"]!=donor["caps"] or p["limits"]!=donor["limits"]):
        raise ValueError("Different baseline task or gates")
    dowel = control.loaded.enc.cam.seq.prior.static.dowel
    geo,bc = dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    candidate,props,mass = design_pair(geo,bc,nominal)
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(candidate)
    plan = dict(source=dict((POSTURES,control.SOURCE,control.loaded.source.AK70,donor_ref)),
                parent_sha256=p["design"]["arm_sha256"], candidate_sha256=props["design_sha256"],
                delta_length_m=DELTA_M, commanded_world_m=p["command_m"], world_goal_m=p["goal_m"],
                seed_source_release_sha256=p["release_sha256"], seeds=p["seeds"], ik=p["ik"],caps=p["caps"],
                limits=p["limits"],load_kg=p["payload_kg"],policy_sha256=p["policy_sha256"])
    seal = io.digest(plan)
    attempts = []
    for name, seed in p["seeds"]:
        r = dict(seed=name,status="seed_outside_travel",ik=None,endpoint=None,joint_change_rad=None)
        attempts.append(r)
        if not candidate.within_limits(seed,tol=0):
            continue
        ik = bc.solve_position(candidate,p["command_m"],seed,p["ik"]["position_tolerance_m"],
                               p["ik"]["output_limits_nm"],p["ik"]["iterations_per_seed"],2700.)
        r.update(ik=ik,status="ik_failed")
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            continue
        q = ik["retarget_q_rad"]
        ep = dowel.endpoint(candidate,props,stock,q,p["goal_m"],mass,dict(donor,payload_kg=p["payload_kg"]))
        r.update(endpoint=ep,joint_change_rad=math.dist(q,release["q_rad"]),
                 status="static_pass" if ep["eligible"] else "static_failed")
    return dict(schema="daedalus.ak70_encoder_shorter_link.v1",plan=plan,plan_sha256=seal,
                baseline=dict(properties=nominal["properties"],mass_kg=p["design"]["mass_kg"],rows=baseline["rows"],selected=baseline["selected"]),
                candidate=dict(properties=props,mass_kg=mass,rows=attempts,selected=control.choose(attempts)),
                candidate_release=None,connection=None,dynamics=None,
                scope="Single hypothetical second 20 mm length reduction, same section, drive and payload. "
                      "Archived base-frame command reused; no new design-specific policy observation. "
                      "Original release supplies numerical IK seeds only. Position-only stationary endpoint gates.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
