"""Matched gravity and gravity-plus-inertia normal stresses at the four forearm root corners."""
import json
import numpy as np

from .embodiment_fixture_wrench import (DEVELOPMENT_IDS, GRAVITY_SHA256, IK_SHA256, ROOT, frozen,
                                        frozen_arms, load_paths, segment_samples, wrench)

WRENCH_SHA256 = "bcc330b528a839f47894597a1f9bf34bc1b3e961309f4b5324715e616d6aa135"


def corners(link,force,moment):
    props=link.genome.section_properties()
    section=link.genome.section
    axial=force[0]/props.area_m2
    return {(sy,sz):float(axial-moment[2]*sy*section.outer_height_m/(2*props.i_x_m4)
                          +moment[1]*sz*section.outer_width_m/(2*props.i_y_m4))
            for sy in (-1,1) for sz in (-1,1)}


def evaluate(arm,design,gravity,verified,com):
    if verified["status"]!="verified":
        return dict(status="unassessed_wrench",sites=0)
    q=np.array([r["q_rad"] for r in design["waypoints"]])
    section=arm.link("forearm")
    peaks={}
    sites=0
    max_gravity_error=0.
    max_bending=0.
    for i,j,p,v,a in segment_samples(q,np.linspace(0.,2.,len(q)),8):
        loads=wrench(arm,p,v,a,gravity["payload_kg"],com)
        max_bending=max(max_bending,loads["bending_nm"])
        static=corners(section,loads["gravity_force_n"],loads["gravity_moment_nm"])
        dynamic=corners(section,loads["effective_force_n"],loads["effective_moment_nm"])
        if j in (0,8):
            frozen_site=gravity["knots"][i+(j==8)]
            max_gravity_error=max(max_gravity_error,abs(max(static.values())-frozen_site["maximum_signed_corner_pa"]),
                                  abs(min(static.values())-frozen_site["minimum_signed_corner_pa"]))
        for (sy,sz),normal in dynamic.items():
            g=static[sy,sz]
            metrics=dict(dynamic_magnitude_pa=abs(normal),gravity_magnitude_pa=abs(g),
                         absolute_signed_change_pa=abs(normal-g),increase_in_magnitude_pa=abs(normal)-abs(g))
            for key,value in metrics.items():
                if key not in peaks or value>peaks[key]["value_pa"]:
                    peaks[key]=dict(value_pa=value,gravity_pa=g,effective_pa=normal,inertial_change_pa=normal-g,
                                    segment=i,subdivision=j,side="right" if j==0 else "left" if j==8 else "interior",
                                    time_s=2*(i+j/8)/(len(q)-1),corner_y_sign=sy,corner_z_sign=sz,
                                    local_axial_force_n=loads["effective_force_n"][0],
                                    local_bending_my_mz_nm=loads["effective_moment_nm"][1:])
        sites+=1
    if (sites!=verified["sites"] or abs(max_bending-verified["peaks"]["bending_nm"]["bending_nm"])>1e-12
            or max_gravity_error>1e-6):
        raise ValueError("Replayed wrench or signed static corner stress disagrees with the frozen reference")
    return dict(status="screened",sites=sites,corner_evaluations=4*sites,peaks=peaks,
                max_gravity_signed_corner_validation_error_pa=max_gravity_error)


def study():
    verified=frozen("embodiment-fixture-wrench-v1.json",WRENCH_SHA256)
    gravity=frozen("embodiment-fixture-gravity-v1.json",GRAVITY_SHA256)
    paths=load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    if verified["split"]!="development" or verified["ik_sha256"]!=IK_SHA256 or verified["gravity_sha256"]!=GRAVITY_SHA256:
        raise ValueError("Unexpected wrench lineage")
    arms={r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    records=[]
    for g in gravity["cases"]:
        if g["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected development task")
        identity={k:g[k] for k in ("task_id","task_sha256","role","design_sha256","payload_kg")}
        w=next(r for r in verified["cases"] if all(r[k]==v for k,v in identity.items()))
        path=next(t for t in paths["tasks"] if t["task_id"]==g["task_id"] and t["task_sha256"]==g["task_sha256"])
        design=next(r for r in path["designs"] if r["role"]==g["role"])
        sha,arm=arms[g["role"]]
        if not sha==design["design_sha256"]==g["design_sha256"]:
            raise ValueError("Mismatched forearm")
        records.append(dict(**identity,**evaluate(arm,design,g,w,verified["payload_center_tool_m"])))
    return dict(schema="daedalus.fixture_stress.v1",split="development",wrench_sha256=WRENCH_SHA256,
                gravity_sha256=GRAVITY_SHA256,ik_sha256=IK_SHA256,cases=records,
                scope="Sampled signed normal stress of a nominal uniform tube from simultaneous axial force and biaxial "
                      "bending. Tension positive. Comparisons use the same physical corner and motion state. "
                      "No shear, stress concentration, flexible-body dynamics, fatigue or displacement prediction.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
