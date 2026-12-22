"""Circular footprint containment in either planar end of the audited rectangular tube."""
import argparse
from hashlib import sha256
import json
import math

from . import embodiment_joint_interface_input as contract


def clearance(y,z,height,width,wall):
    """Signed distance in metres to the closer of the outer boundary and central opening."""
    if not all(math.isfinite(v) for v in (y,z,height,width,wall)) or not 0<2*wall<min(height,width):
        raise ValueError("Invalid coordinates or hollow section")
    outer=min(height/2-abs(y),width/2-abs(z))
    dy=abs(y)-(height/2-wall)
    dz=abs(z)-(width/2-wall)
    inner=math.hypot(max(0.,dy),max(0.,dz))+min(max(dy,dz),0.)
    return min(outer,inner)


def study(endpoint,y_m,z_m,diameter_m=None):
    draft=contract.draft()
    if endpoint not in draft["endpoints"]:
        raise ValueError("Unknown forearm end")
    if diameter_m is not None and (not math.isfinite(diameter_m) or diameter_m<=0):
        raise ValueError("Diameter must be positive and finite")
    audit=json.loads((contract.ROOT/contract.AUDIT).read_bytes())
    directory=contract.ROOT.parents[1]/"artifacts/design/heldout-long-2mm-forearm"
    raw=(directory/"manifest.json").read_bytes()
    if sha256(raw).hexdigest()!=audit["blank_manifest_sha256"]:
        raise ValueError("Blank manifest changed")
    stock=json.loads(raw)
    if (stock["design_sha256"]!=draft["design_sha256"] or stock["step_sha256"]!=draft["blank_step_sha256"]
            or sha256((directory/stock["step_file"]).read_bytes()).hexdigest()!=draft["blank_step_sha256"]):
        raise ValueError("Design or STEP differs from audited stock")
    h,w,t=stock["outer_height_m"],stock["outer_width_m"],stock["wall_thickness_m"]
    distance=clearance(y_m,z_m,h,w,t)
    # In a corner a maximal disk touches both outside edges and the bore corner:
    # r = sqrt(2)*(t-r). A disk on a straight rim has radius at most t/2.
    r=t*math.sqrt(2)/(1+math.sqrt(2))
    y,z=h/2-r,w/2-r
    if not math.isclose(clearance(y,z,h,w,t),r,rel_tol=1e-12):
        raise ValueError("Corner witness inconsistent with section")
    margin=None if diameter_m is None else distance-diameter_m/2
    return dict(design_sha256=stock["design_sha256"],blank_step_sha256=stock["step_sha256"],audit_sha256=contract.AUDIT_SHA,
                endpoint=endpoint,joint=draft["endpoints"][endpoint]["joint"],
                center_forearm_m=[audit["endpoints"][endpoint]["blank_face_center_m"][0],y_m,z_m],
                signed_center_clearance_m=distance,largest_diameter_at_center_m=max(0.,2*distance),
                requested_diameter_m=diameter_m,radial_stock_margin_m=margin,
                geometrically_contained=None if margin is None else (margin>=0 or math.isclose(margin,0.,abs_tol=1e-15)),
                maximum_face_diameter_m=2*r,maximum_witness_yz_m=[y,z],
                scope="Closed circular footprint in the nominal end plane; tangency counts as containment. "
                      "Zero required ligament. No drilling, fit, fastener, tolerances, strength or mating component assumed.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("endpoint",choices=("proximal","distal"))
    cli.add_argument("y_m",type=float)
    cli.add_argument("z_m",type=float)
    cli.add_argument("--diameter-m",type=float)
    args=cli.parse_args()
    print(json.dumps(study(args.endpoint,args.y_m,args.z_m,args.diameter_m),sort_keys=True,indent=2,allow_nan=False))
