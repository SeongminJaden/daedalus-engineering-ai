"""Exact rectangular footprint extrema for an illustrative axial/lateral assembly stack."""
import argparse
from fractions import Fraction as Q
from itertools import product
import json

from . import embodiment_riser_bracket as bracket

PARENT="embodiment-riser-bracket-v1.json"
PARENT_SHA="dfcb9fb3d442238d01aaf4adcfa6504868547d999a9625de8742779dc701be35"


def overlap(center,half,rect):
    value=Q(1)
    for c,h,(lo,hi) in zip(center,half,rect,strict=True):
        value*=max(0,min(c+h,hi)-max(c-h,lo))
    return value


def footprint(half,nominal,errors,outer,inner,tool):
    # Between edge-crossing lines the area is bilinear, so extrema occur at cell vertices.
    axes=[]
    for i,(h,c,e) in enumerate(zip(half,nominal,errors,strict=True)):
        lo,hi=c-e,c+e
        split={edge+sign*h for rect in (outer,inner,tool) for edge in rect[i] for sign in (-1,1)}
        axes.append(sorted({lo,hi}|{x for x in split if lo<x<hi}))
    minima={}
    for center in product(*axes):
        areas=dict(rim=overlap(center,half,outer)-overlap(center,half,inner),tool=overlap(center,half,tool))
        for name,val in areas.items():
            if name not in minima or val<minima[name][0]:
                minima[name]=(val,center)
    return {k:dict(area_mm2=float(a),witness_center_yz_mm=list(map(float,center))) for k,(a,center) in minima.items()}


def study(length_error=.10,standoff_error=.15,y_error=1.5,z_error=.5):
    errors=[Q(str(v)) for v in (length_error,standoff_error,y_error,z_error)]
    if min(errors)<0:
        raise ValueError("Tolerance half widths must be nonnegative and finite")
    dl,ds,dy,dz=errors
    fb=bracket.sphere.sampled.feedback
    load=fb.runner.fixture.load
    source=load(PARENT,PARENT_SHA)
    box=load(bracket.PARENT,source["parent_sha256"])
    sph=load(bracket.tool.PARENT,box["parent_sha256"])
    inter=load(bracket.sphere.PARENT,sph["parent_sha256"])
    links=load(bracket.sphere.interpolation.PARENT,inter["parent_sha256"])
    mm=lambda v:Q(str(v))*1000
    nominal,=(r for r in source["cases"] if r["name"]=="nominal")
    length=mm(nominal["length_m"])
    box_half=[Q(str(v))/2 for v in box["unrotated_size_xyz_mm"]]
    ctr=[mm(v) for v in box["center_tool_m"]]
    span=ctr[0]-box_half[1] # 90 degrees about tool Z
    if dl>=length or ds>=span:
        raise ValueError("Installed length and standoff must remain positive")
    half=[mm(v)/2 for v in source["size_yz_m"]]
    outer_half=[mm(v)/2 for v in links["link_size_local_xyz_m"][bracket.sphere.MOUNT][1:]]
    wall=mm(source["assumed_open_flange_wall_m"])
    outer=[(-h,h) for h in outer_half]
    inner=[(-h+wall,h-wall) for h in outer_half]
    tool=[(c-h,c+h) for c,h in zip(ctr[1:],[box_half[0],box_half[2]],strict=True)]
    lateral=[mm(nominal["center_y_m"]),Q(0)]
    minimum=footprint(half,lateral,[dy,dz],outer,inner,tool)
    gaplo=span-ds-(length+dl)
    gaphi=span+ds-(length-dl)
    full=4*half[0]*half[1]
    # Largest independent +/- Y displacement keeping the footprint on the nominated +Y rim strip.
    strip=min(lateral[0]-half[0]-inner[0][1],outer[0][1]-lateral[0]-half[0])
    if span!=length or not nominal["both_full_faces_contact"]:
        raise ValueError("Frozen nominal contact mismatch")
    return dict(schema="daedalus.riser_bracket_tolerance.v1",parent_sha256=PARENT_SHA,
                nominal_length_mm=float(length),nominal_standoff_mm=float(span),nominal_contact_area_mm2=float(full),
                tolerances_mm=dict(zip(("length","standoff","placement_y","placement_z"),map(float,errors),strict=True)),
                signed_gap_mm=[float(gaplo),float(gaphi)],
                worst_gap_witness=dict(standoff_mm=float(span+ds),length_mm=float(length-dl)),
                worst_interference_witness=dict(standoff_mm=float(span-ds),length_mm=float(length+dl)),
                minimum_adjustment_mm=dict(shorten=float(max(0,-gaplo)),extend=float(max(0,gaphi)),total_travel=float(gaphi-gaplo)),
                minimum_projected_footprints=minimum,full_rim_strip_y_tolerance_mm=float(strip),
                proposed_joint="Measure the installed standoff and strut, adjust the effective axial length in either direction "
                "then lock it. Locate the strut on the +Y rim with a lateral guide; apply the reported footprint limit.",
                full_geometry_guaranteed_without_adjustment=bool(gaplo==gaphi==0 and all(Q(str(r["area_mm2"]))==full for r in minimum.values())),
                scope="Independent bounded translations; fixed parallel faces and fixed cross sections. Areas are projected "
                      "support available once axial contact is established. No fastener, preload, tolerance on section "
                      "dimensions, strength, collision recheck or inertial change is included.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name,default in (("length",.10),("standoff",.15),("y",1.5),("z",.5)):
        parser.add_argument("--"+name+"-tol-mm",type=float,default=default)
    a=parser.parse_args()
    print(json.dumps(study(a.length_tol_mm,a.standoff_tol_mm,a.y_tol_mm,a.z_tol_mm),indent=2,sort_keys=True,allow_nan=False))
