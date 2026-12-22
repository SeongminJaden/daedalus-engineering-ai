"""Incremental static root stresses from a specified tool-frame load on archived arch poses."""
import argparse
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from physics.mechanics.torsion import thin_closed_section
from .embodiment_fixture_stress import corners
from . import embodiment_arch_origin_wall as origin


def root_wrench(pose,frame,force_n,couple_nm,offset_m):
    vectors=np.asarray([force_n,couple_nm,offset_m],dtype=float)
    if frame!="tool" or vectors.shape!=(3,3) or not np.isfinite(vectors).all():
        raise ValueError("Expected finite tool-frame force, free couple and application offset")
    tool=pose.tool
    root=pose.link_transforms["forearm"]
    rot=root[:3,:3].T@tool[:3,:3]
    arm=root[:3,:3].T@(tool[:3,3]-root[:3,3])+rot@vectors[2]
    force=rot@vectors[0]
    return force,rot@vectors[1]+np.cross(arm,force)


def stresses(link,force,moment):
    sec=link.genome.section
    t=sec.wall_thickness_m
    h,w=sec.outer_height_m-t,sec.outer_width_m-t
    torsion=thin_closed_section(moment[0],h*w,t,2*(h+w),get_material(link.genome.material_id).shear_modulus_pa)
    shear=float(torsion.max_shear_stress_pa)
    normal=corners(link,force,moment)
    return dict(force_local_n=list(force),moment_local_nm=list(moment),signed_torsion_shear_pa=shear,
                corner_normal_pa=list(normal.values()),peak_abs_normal_pa=max(map(abs,normal.values())),
                peak_von_mises_pa=max(math.hypot(s,math.sqrt(3)*shear) for s in normal.values()))


def verify_design(arm,sha):
    if origin.middle.digest(arm.model_dump(mode="json"))!=sha:
        raise ValueError("Forearm design mismatch")


def study(force_n=(0.,-1.,0.),couple_nm=(.05,0.,0.),offset_m=(0.,0.,.02)):
    src=origin.prior.base.retime.policy.segments.load(*origin.SOURCE)
    ref,thin=origin.prior.arms()
    groups=[]
    # Both wall-specific identities at this translation are independently archived.
    walls_source=("embodiment-arch-origin-wall-v1.json","5c3e39415b0ea8b416261c7e7e884d460ba171e69aa7045c778246495a318576")
    paired=origin.prior.base.retime.policy.segments.load(*walls_source)
    route,=(r for r in src["references"] if r["record_id"]==paired["record_id"])
    verify_design(ref,route["design_sha256"])
    for group in paired["results"]:
        trial=route["policies"][group["policy"]]
        if origin.middle.digest(trial)!=group["reference_sha256"]:
            raise ValueError("Reference mismatch")
        for c in group["cases"]:
            arm=thin if c["wall_mm"]==2 else origin.prior.dyn.arch.wall.section_arm(ref,(50,70,3))
            verify_design(arm,c["design_sha256"])
            rows=[]
            for r in trial["rows"]:
                response=zero=None
                if r["passes"]:
                    pose=forward_kinematics(arm,r["retained_q_rad"])
                    response=stresses(arm.link("forearm"),*root_wrench(pose,"tool",force_n,couple_nm,offset_m))
                    zero=stresses(arm.link("forearm"),*root_wrench(pose,"tool",[0.]*3,[0.]*3,offset_m))
                rows.append(dict(knot=r["sample"],q_rad=r["retained_q_rad"],response=response,zero_control=zero))
            groups.append(dict(policy=group["policy"],wall_mm=c["wall_mm"],design_sha256=c["design_sha256"],
                               reference_sha256=group["reference_sha256"],samples=rows))
    return dict(schema="daedalus.arch_wrench_stress.v1",sources=dict([origin.SOURCE,walls_source]),
                checkpoint_sha256=src["checkpoint_sha256"],teacher_sha256=src["teacher_sha256"],task_id=route["task_id"],
                record_id=route["record_id"],split=route["split"],origin_m=route["target_base_m"][0],frame="tool",
                force_n=list(force_n),free_couple_nm=list(couple_nm),offset_from_tcp_m=list(offset_m),cases=groups,
                scope="Incremental external static load alone. Tool-local force applied at offset plus free couple. "
                      "Clamped uniform tube, axial/biaxial bending and single-cell thin-wall torsional shear; "
                      "no transverse-force shear, warping, corner concentration, gravity, dynamics or allowable.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--force-n",nargs=3,type=float,default=(0,-1,0))
    cli.add_argument("--couple-nm",nargs=3,type=float,default=(.05,0,0))
    cli.add_argument("--offset-m",nargs=3,type=float,default=(0,0,.02))
    args=cli.parse_args()
    print(json.dumps(study(args.force_n,args.couple_nm,args.offset_m),indent=2,sort_keys=True,allow_nan=False))
