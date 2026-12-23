"""Join frozen-command fidelity, clamped-forearm loading and six-axis static hold demand."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from . import embodiment_arch_probe_command_fidelity as fidelity
from . import embodiment_arch_wrench_torque as torque

SOURCE = ("embodiment-arch-probe-command-fidelity-v1.json",
          "8e5d311fdc765d433fbb7310835c3175116c6494ca15f07ca2b52913009e43ad")
HOLD = ("embodiment-arch-probe-gauge-torque-v1.json",
        "053fa4518c9729138ef81f4438e7a90dd5308f36b1d4a00edae9ea8738ca2329")


def study():
    search=fidelity.search
    fixed=search.prior.frontier.prior.support.grid.fixed
    src=fixed.load(*SOURCE)
    hold=fixed.load(*HOLD)
    nom=fixed.load(*search.sensitivity.SOURCE)
    robust=fixed.load(*fidelity.pareto.SOURCE)
    route_file=search.prior.frontier.prior.support.grid.base.stock.SOURCE
    route=fixed.load(*route_file)
    if (any(src["sources"][n]!=h for n,h in (search.sensitivity.SOURCE,fidelity.pareto.SOURCE,route_file))
            or any(d["policy_contract_sha256"]!=src["policy_contract_sha256"] or d["task"]!=src["task"]
                   for d in (hold,nom,robust)) or hold["wrench"]!=src["wrench"]):
        raise ValueError("Task, checkpoint, reference or wrench mismatch")
    w=src["wrench"]
    rows=[]
    for row in src["rows"]:
        def pair(records):
            found,=(r for r in records if all(r[k]==row[k] for k in
                    ("pair_id","seed_sha256","target_sha256","response_sha256")) and r["height_mm"]==src["base_height_mm"])
            return found
        n,=(c["states"]["clone"] for c in pair(nom["rows"])["designs"] if c["design_sha256"]==row["design_sha256"])
        m,=(c["states"]["clone"] for c in pair(robust["rows"])["designs"] if c["design_sha256"]==row["design_sha256"])
        control,=(c for c in pair(hold["cases"])["candidates"] if c["design_sha256"]==row["design_sha256"])
        arm=fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        arm.tool_offset_m+=route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m=src["base_height_mm"]/1000
        arm=search.prior.beam.registered.prior.wall.section_arm(arm,(50,70,src["wall_mm"]))
        if fixed.bc._digest(arm.model_dump(mode="json"))!=row["design_sha256"]:
            raise ValueError("Gauge design differs")
        link=arm.link("forearm")
        coeff=search.prior.beam.coefficients(link)
        density=get_material(link.genome.material_id).density_kg_m3
        if density!=control["density_kg_m3"]:
            raise ValueError("Density mismatch")
        states={}
        for label,q in (("original",n["initial"]["q_rad"]),("nominal_opt",n["final"]["q_rad"]),("minimax",m["final_q_rad"])):
            archived=row["states"][label]
            if fixed.bc._digest(q)!=archived["q_sha256"]:
                raise ValueError("State digest mismatch")
            pose=forward_kinematics(arm,q)
            load=search.prior.beam.demand(arm,pose,w,coeff)
            if load["tcp_displacement_base_m"]!=archived["displacement_base_m"] or pose.tool_position().tolist()!=archived["rigid_tcp_m"]:
                raise ValueError("Signed displacement or rigid tool mismatch")
            gravity=torque.gravity_torques(arm,q,density)
            external=torque.external_torque(arm,q,w["force_n"],w["free_couple_nm"],w["offset_from_tcp_m"],frame=w["frame"])
            required=(gravity-external).tolist()
            if label=="original" and required!=control["states"]["clone"]["required_hold_nm"]:
                raise ValueError("Archived holding control mismatch")
            states[label]=dict(q_sha256=archived["q_sha256"],goal_error_m=archived["goal_error_m"],
                               command_error_m=archived["command_error_m"],structural=load,
                               gravity_hold_nm=gravity.tolist(),external_nm=external.tolist(),required_hold_nm=required)
        rows.append(dict(**{k:v for k,v in row.items() if k!="states"},forearm_mass_kg=control["forearm_mass_kg"],
                         density_kg_m3=density,states=states))
    return dict(schema="daedalus.arch_probe_command_loads.v1",sources=dict([SOURCE,HOLD,search.sensitivity.SOURCE,
                fidelity.pareto.SOURCE,route_file]),task=src["task"],policy_contract_sha256=src["policy_contract_sha256"],
                wrench=w,base_height_mm=src["base_height_mm"],wall_mm=src["wall_mm"],joint_names=hold["joint_names"],
                rows=rows,scope="Clamped forearm beam: incremental external wrench only. Six-axis rigid static hold: "
                "gravity compensation minus external wrench torque at zero payload. Original hold verified against "
                "archived control; corrected holds recomputed. No allowables, actuator ratings or feasibility verdict.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
