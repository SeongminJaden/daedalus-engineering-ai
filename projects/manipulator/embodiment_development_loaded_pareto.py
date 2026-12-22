"""Four-objective Pareto screen on frozen inspection traces with a 250 g TCP load."""
import json
import math
import numpy as np
from core.materials import get_material
from . import embodiment_development_payload_feedback as feedback

payload = feedback.study_load
replay = payload.basis.replay
prior = payload.prior
METRICS = ("mass_kg","peak_torque_nm","peak_stress_pa","peak_tip_displacement_m")


def frontier(candidates):
    for row in candidates:
        if not all(math.isfinite(row[k]) for k in METRICS):
            raise ValueError("Incomplete objective")
    return [r["design_sha256"] for r in candidates if not any(
        all(t[k]<=r[k] for k in METRICS) and any(t[k]<r[k] for k in METRICS) for t in candidates)]


def assess(case, wall, original, archived):
    arm=replay.screen.section_arm(prior.model._changed_forearm_length(prior.model.build_arm(),case["forearm_change_m"]),
                                  (50,70,case["wall_mm"]))
    design=prior.model._digest(arm.model_dump(mode="json"))
    if design!=wall["design_sha256"] or design!=case["design_sha256"] or case["reference_run_id"]!=original["rollout"][0]["run_id"]:
        raise ValueError("Design or reference mismatch")
    link=arm.link("forearm")
    props=link.genome.section_properties()
    modulus=get_material(link.genome.material_id).axial_modulus_pa()
    beam=(link.length_m,modulus*props.i_y_m4,modulus*props.i_x_m4)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child==link.name)
    samples=[]
    for r,d,b,ref,old,w in zip(case["rollout"],case["dynamics"],case["matched_structure"],
                               original["rollout"],original["dynamics"],wall["rows"],strict=True):
        if (not b["matched"] or b["wall_screen_row"]!=w or r["design_sha256"]!=design or d["design_sha256"]!=design
                or r["row_id"]!=d["source_row_id"] or not replay.load_match(r,d,ref,old,w)):
            raise ValueError("Prescribed inputs differ from wall screen")
        row=dict(step=r["step"],source_row_id=r["row_id"],effective=None)
        q=np.array(r["q_rad"])
        for mode in ("gravity","effective"):
            if mode=="effective" and d["dynamic_passes"] is None:
                continue
            v,a=(np.zeros_like(q),np.zeros_like(q)) if mode=="gravity" else (np.array(d["qd_rad_s"]),np.array(d["qdd_rad_s2"]))
            m,g,c=payload.point_terms(arm,q,v,.25,[0.,0.,0.])
            base=r["static_holding_torque_nm"] if mode=="gravity" else d["dynamic_torque_nm"]
            torque=np.array(base)+m@a+g+c
            wrench=prior.wrench(arm,q,v,a,.25,[0.,0.,0.])
            if abs(torque[elbow]-wrench["projected_elbow_output_nm"])>1e-8:
                raise ValueError("Effective elbow moment mismatch")
            response=prior.beam.response(arm,beam,(q,v,a),.25,wrench,"effective")
            row[mode]=dict(torque_nm=torque.tolist(),peak_torque_nm=float(max(abs(torque))),peak_stress_pa=response["peak_stress_pa"],
                           peak_tip_displacement_m=response["tip_displacement_m"])
            if archived:
                check=archived["rows"][r["step"]][mode][1]
                if (check["torque_nm"]!=row[mode]["torque_nm"] or check["peak_stress_pa"]!=row[mode]["peak_stress_pa"]
                        or check["tip_displacement_m"]!=row[mode]["peak_tip_displacement_m"]):
                    raise ValueError("Loaded 4 mm baseline differs")
        samples.append(row)
    peaks={k:max(s["effective"][k] for s in samples if s["effective"]) for k in METRICS[1:]}
    return dict(design_sha256=design,length_m=link.length_m,wall_mm=case["wall_mm"],mass_kg=link.mass_kg(2700.),
                **peaks,samples=samples,unloaded_task_scores=case["tracking"])


def study():
    read=prior.geom.task.postures.prior.load
    trace=read(*payload.basis.SOURCE)
    wall=read(*replay.SOURCE)
    original=read(*prior.geom.SOURCE)
    controls=read(*feedback.SOURCE)
    designs={w["design_sha256"]:w for c in wall["cases"] for w in c["walls"]}
    refs={c["rollout"][0]["run_id"]:c for c in original["cases"]}
    loaded={c["design_sha256"]:c for c in controls["cases"]}
    rows=[assess(c,designs[c["design_sha256"]],refs[c["reference_run_id"]],loaded.get(c["design_sha256"])) for c in trace["cases"]]
    result=dict(schema="daedalus.inspection_loaded_pareto.v1",replay_sha256=payload.basis.SOURCE[1],walls_sha256=replay.SOURCE[1],
                reference_sha256=prior.geom.SOURCE[1],loaded_control_sha256=feedback.SOURCE[1],point_payload_kg=.25,tool_com_m=[0.,0.,0.],
                cases=rows,pareto_design_sha256=frontier(rows),minimized_objectives=METRICS,
                scope="Mass and three interior effective-load peaks on each design's frozen unloaded trajectory. Both endpoint motion loads unassessed. Static loads available at all poses. Unloaded tracking only. No manufacturing, service allowable, deformed motion, ranking weights or loaded controller validation.")
    return dict(result,content_sha256=prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
