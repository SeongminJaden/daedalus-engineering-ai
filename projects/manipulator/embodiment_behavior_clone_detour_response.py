"""Instantaneous beam stress and forearm-end deflection on the two detour motions."""
import json

import numpy as np
from core.materials import get_material
from . import embodiment_behavior_clone_detour_inertia as inertia
from .embodiment_fixture_curvature import tip_response
from .embodiment_fixture_stress import corners

SOURCE = ("embodiment-behavior-clone-detour-inertia-v1.json",
          "c199932c7d91db323e10d774603469e7da802a65935bff6dc505558cc11fc818")
fb = inertia.fb


def response(arm, beam, state, mass, archived, field):
    dist = inertia.distributed.loads(arm,*state,mass,[0.,0.,0.])
    force, moment = dist["total_root_force_n"], dist["total_root_moment_nm"]
    for result, key in ((force,field+"_force_n"),(moment,field+"_moment_nm")):
        if not np.allclose(result,archived[key],atol=1e-10,rtol=0):
            raise ValueError("Recomputed root load differs from verified archive")
    _, tip = tip_response(*beam,dist)
    _, integrated = tip_response(*beam,dist,quadrature=True)
    if not np.allclose(tip,integrated,rtol=0,atol=1e-16):
        raise ValueError("Beam curvature integration mismatch")
    stresses = corners(arm.link("forearm"),force,moment)
    return dict(corner_stress_pa=list(stresses.values()),peak_stress_pa=max(map(abs,stresses.values())),
                tip_local_m=tip.tolist(),tip_displacement_m=float(np.linalg.norm(tip)))


def study():
    reference=fb.dynamics.load(*SOURCE)
    motions=fb.dynamics.load(*inertia.SOURCE)
    if reference["source_sha256"]!=inertia.SOURCE[1] or reference["payload_kg"]!=motions["payload_kg"]:
        raise ValueError("Mismatched load and motion sources")
    original=inertia.replay.structural.beam.split.model.source.matched.inputs()[-2]
    cases={}
    for wall in (2,3):
        name=f"{wall}mm"
        arm=inertia.replay.structural.beam.section_arm(original,(50,70,wall))
        link=arm.link("forearm")
        section=link.genome.section_properties()
        modulus=get_material(link.genome.material_id).axial_modulus_pa()
        beam=(link.length_m, modulus*section.i_y_m4, modulus*section.i_x_m4)
        cases[name]={}
        for key,leg in motions["cases"][name]["legs"].items():
            verified=reference["cases"][name][key]
            if verified["plant_sha256"]!=fb.bc._digest(arm.model_dump(mode="json")) or verified["trace_sha256"]!=fb.bc._digest(leg["samples"]):
                raise ValueError("Unexpected plant or motion")
            rows=[]
            for s,old in zip(leg["samples"],verified["samples"],strict=True):
                if s["substep"]!=old["substep"]:
                    raise ValueError("Unmatched sample")
                q,v,a=(np.array(s[k]) for k in ("q_rad","v_rad_s","a_rad_s2"))
                zero=np.zeros_like(q)
                gravity=response(arm,beam,(q,zero,zero),reference["payload_kg"],old,"gravity")
                effective=response(arm,beam,(q,v,a),reference["payload_kg"],old,"effective")
                rows.append(dict(substep=s["substep"],gravity=gravity,effective=effective,
                                 max_corner_stress_change_pa=float(max(abs(np.subtract(
                                     gravity["corner_stress_pa"],effective["corner_stress_pa"])))),
                                 tip_vector_change_m=float(np.linalg.norm(np.subtract(
                                     effective["tip_local_m"],gravity["tip_local_m"])))))
            peaks={mode:{metric:max(rows,key=lambda r:r[mode][metric])["substep"] for metric in
                         ("peak_stress_pa","tip_displacement_m")} for mode in ("gravity","effective")}
            cases[name][key]=dict(trace_sha256=verified["trace_sha256"],samples=rows,peak_substeps=peaks)
    return fb.bc.seal(dict(schema="daedalus.bc_detour_response.v1",source_sha256=SOURCE[1],cases=cases,
        payload_kg=reference["payload_kg"],sample_hz=192,corner_yz_signs=[[-1,-1],[-1,1],[1,-1],[1,1]],
        scope="Independent instantaneous equilibria on a clamped uniform tube. Signed axial plus biaxial root "
              "corner stress and local transverse forearm-end displacement. Includes distributed translational "
              "and rotary inertia and distal loads. No flexible vibration, damping, intersample bound or tool displacement."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
