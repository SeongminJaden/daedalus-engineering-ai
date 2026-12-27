"""Fixed-load encoder posture screen for two rectangular hollow section alternatives."""
import json

from core.assembly import forward_kinematics
from . import embodiment_encoder_index_target as encoder
from . import embodiment_encoder_payload_attribution as attribution

LOAD = .100
ROSTER = ((40,80,3.56),(40,80,4.),(40,90,3.5))
ATTR = ("embodiment-encoder-payload-attribution-v1.json",
        "508de054aba76ce066958e9f9f899cc2a8df8fcaac4e2d0b68edf1329ef4f4fa")


def select(rows):
    eligible=[r for r in rows if r["stationary_pass"]]
    if not eligible:
        return None
    best=min(eligible,key=lambda r:(r["mass_kg"],r["target"]["load"]["stress_pa"],r["design_sha256"]))
    return best["design_sha256"]


def report():
    io=encoder.io
    src=encoder.cam.seq.prior.replay.source
    refs=(ATTR,attribution.SOURCE,src.NOMINAL)
    attr,target,donor=map(io.pinned,refs)
    p=target["plan"]
    if (attr["plan_sha256"]!=io.digest(p) or p["sources"].get(src.NOMINAL[0])!=src.NOMINAL[1]
            or attr["sources"].get(attribution.SOURCE[0])!=attribution.SOURCE[1]
            or tuple(donor["section_mm"])!=ROSTER[0]):
        raise ValueError("Mismatched task or donor geometry")
    plan=dict(sources=dict(refs),policy_sha256=p["policies"]["radial"],goals_m=[encoder.goal()],
              load_kg=LOAD,sections_mm=ROSTER,outer_envelope_mm=[40,90],caps=p["caps"],limits=p["limits"],
              construction="Assumed uniform hollow rectangular stock, unchanged material, centerline and joint frames. "
                           "Original outer section, thicker same-envelope wall, and 10 mm taller stock.",
              objective="Minimum modeled mass among static start and fixed target passes, then endpoint stress and design digest.")
    seal=io.digest(plan)
    dowel=encoder.cam.seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    rows=[]
    for name,offset in dowel.LENGTHS:
        base=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),offset),ROSTER[0])
        original=geo.properties(base)
        t,=[r for r in target["rows"] if r["design"]==name and r["policy"]=="radial"]
        a,=[r for r in attr["rows"] if r["design"]==name and r["policy"]=="radial"]
        control,=[s for s in a["samples"] if s["payload_kg"]==LOAD]
        q0,q1=p["joint_seed_rad"],t["ik"]["retarget_q_rad"]
        if (original["design_sha256"]!=a["design_sha256"] or a["pose_sha256"]!=io.digest(q1)
                or a["policy_sha256"]!=plan["policy_sha256"] or a["command_m"]!=t["command_m"]):
            raise ValueError("Unmatched policy or endpoint")
        for dims in ROSTER:
            arm=geo.section_arm(base,dims)
            props=geo.properties(arm)
            mass=t["mass_kg"]+(props["beam"]["mass_kg"]-original["beam"]["mass_kg"])
            stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
            if (forward_kinematics(arm,q0).tool_position().tolist()!=t["tool_m"]
                    or forward_kinematics(arm,q1).tool_position().tolist()!=t["endpoint"]["tcp_m"]):
                raise ValueError("Section moved the registered command or target frame")
            def screen(q,goal):
                return dowel.endpoint(arm,props,stock,q,goal,mass,dict(donor,payload_kg=LOAD))
            start,end=screen(q0,t["tool_m"]),screen(q1,encoder.goal())
            if dims==ROSTER[0] and (control["load"]!=end["load"] or control["checks"]!=end["checks"]):
                raise ValueError("Failed 100 g stationary control parity")
            rows.append(dict(length=name,parent_sha256=original["design_sha256"],design_sha256=props["design_sha256"],
                section_mm=dims,material_id=arm.link("forearm").genome.material_id,mass_kg=mass,properties=props,
                frozen_command_m=t["command_m"],start=start,target=end,stationary_pass=start["eligible"] and end["eligible"],
                dynamic_outcome=None))
    return dict(schema="daedalus.encoder_section_pair.v1",plan=plan,plan_sha256=seal,rows=rows,selected_static=select(rows),
                scope="Reused encoder fixture. All 100 g starts are prescribed from archived joint angles. No commissioning, "
                      "transition, dynamics, fixture fit or vendor stock qualification is inferred.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
