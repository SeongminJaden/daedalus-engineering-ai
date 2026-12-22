"""Mass properties of the sampled 12.5 mm wrist-rib assemblies in forearm coordinates."""
import json
import numpy as np

from . import embodiment_behavior_clone_detour_rib_trace as trace

SOURCE = ("embodiment-behavior-clone-detour-rib-trace-v1.json",
          "8fb4bc30d827b1c06e7b85f80a08a19c34f123a92def7052e60ccd8487a02444")
step = trace.width.step
inserts = step.hub.bridge.inserts
pair = inserts.pair


def properties(parts):
    mass = np.array([p["mass_kg"] for p in parts])
    centers = np.array([p["center_m"] for p in parts])
    sizes = np.array([p["dimensions_m"] for p in parts])
    if not (np.isfinite(mass).all() and np.isfinite(centers).all() and np.isfinite(sizes).all()
            and (mass>0).all() and (sizes>=0).all()):
        raise ValueError("Invalid component")
    com = np.average(centers,axis=0,weights=mass)
    tensor = np.zeros((3,3))
    for m,dims,d in zip(mass,sizes,centers-com,strict=True):
        tensor += m*(np.diag(np.sum(dims**2)-dims**2)/12 + np.eye(3)*(d@d)-np.outer(d,d))
    moments = np.linalg.eigvalsh(tensor)
    if moments[0]<=0 or moments[2] > moments[:2].sum()+1e-15 or not np.allclose(tensor,tensor.T,atol=1e-16,rtol=0):
        raise ValueError("Invalid rigid-body inertia")
    return dict(mass_kg=mass.sum(),center_of_mass_m=com.tolist(),inertia_com_kg_m2=tensor.tolist(),
                principal_moments_kg_m2=moments.tolist())


def components(dims, wall, setback, profile, density):
    w,h,_ = dims
    left,right = [setback[k]["trim_mm"] for k in ("elbow","wrist")]
    length = setback["combined"]["remaining_length_mm"]
    full = left+length+right
    pieces = []
    def add(name,center,size,mass=None):
        d=np.asarray(size)*.001
        pieces.append(dict(name=name,center_m=(np.asarray(center)*.001).tolist(),dimensions_m=d.tolist(),
                           mass_kg=float(np.prod(d)*density if mass is None else mass)))
    for sign in (-1,1):
        add(f"tube_y_{sign}",[left+length/2,sign*(h-wall)/2,0],[length,wall,w])
        add(f"tube_z_{sign}",[left+length/2,0,sign*(w-wall)/2],[length,h-2*wall,wall])
    stock=(np.array([full/2000,0,0]),np.eye(3),np.array([full,h,w])/2000)
    bore_h = h-2*wall
    for end,trim in (("elbow",left),("wrist",right)):
        for name,(c,_,half) in inserts.components(stock,bore_h,profile,trim+pair.ENGAGEMENT_MM,end):
            add(end+"_"+name,c*1000,half*2000)
    span = bore_h/2-profile[2]
    add("elbow_rib",[0,-span/2,0],[step.hub.bridge.RIB_AXIAL_MM,span,step.hub.bridge.RIB_WIDTH_MM])
    for name,(x0,x1,y0,y1) in step.local_solids(span).items():
        add("wrist_rib_"+name,[full+(x0+x1)/2,(y0+y1)/2,0],[x1-x0,y1-y0,12.5])
    for name,center in (
        ("elbow_joint",[0,0,0]),("wrist_joint",[full,0,0]),
        ("elbow_tube",[left+pair.ENGAGEMENT_MM/2,-bore_h/2,0]),
        ("wrist_tube",[full-right-pair.ENGAGEMENT_MM/2,-bore_h/2,0]),
    ):
        add(name+"_hardware",center,[0,0,0],pair.SET_MASS_G*.001)
    return pieces


def study():
    read = trace.prior.fb.dynamics.load
    verified = read(*SOURCE)
    widths = read(*trace.SOURCE)
    budgets = read(*pair.SOURCE)
    setbacks = read(*pair.budget.SETBACK)
    if verified["source_sha256"] != trace.SOURCE[1] or budgets["setback_source_sha256"] != pair.budget.SETBACK[1]:
        raise ValueError("Parent identity mismatch")
    geometry = {r["design_sha256"]:r for r in setbacks["designs"] if "design_sha256" in r}
    scoped = [r for r in widths["rows"] if r["first_passing_tested_width_mm"]==12.5]
    rows=[]
    for row in scoped:
        dims=row["dimensions_mm"]
        sha=row["design_sha256"]
        old=next(r for r in row["options"] if r["width_mm"]==12.5)
        states={}
        for key,delta in (("thin",-1),("nominal",0),("thick",1)):
            matches=[p["passes"] for c in verified["cases"] for p in c["evaluated"]
                     if (p["design_sha256"],p["wall_case"],p["width_mm"])==(sha,key,12.5)]
            if matches != [True]*4:
                raise ValueError("Missing passing trajectory check")
            t=dims[2]+delta*budgets["illustrative_symmetric_wall_tolerance_mm"]
            parts=components(dims,t,geometry[sha]["result"],row["channel_mm"],budgets["density_kg_m3"])
            props=properties(parts)
            expected=(budgets["cap_g"]-old["cases"][key]["margins"]["mass_g"])/1000
            if abs(props["mass_kg"]-expected)>1e-12:
                raise ValueError("Archived assembly mass mismatch")
            states[key]=dict(wall_mm=t,components=parts,expected_mass_kg=expected,**props)
        rows.append(dict(dimensions_mm=dims,section_design_sha256=sha,channel_mm=row["channel_mm"],wrist_width_mm=12.5,cases=states))
    return trace.prior.fb.bc.seal(dict(schema="daedalus.bc_detour_composite.v1",source_sha256=SOURCE[1],
        width_archive_sha256=trace.SOURCE[1],budget_sha256=pair.SOURCE[1],setback_sha256=pair.budget.SETBACK[1],
        frame="Forearm link: elbow origin, +X toward wrist, Y tube height, Z tube width. Inertia about COM in these axes.",
        scope="Uniform gross solids with fixed outer dimensions. Four provisional 3 g point masses rigidly assigned "
        "to the forearm: one at each joint origin and one at each insertion midpoint on the inner web contact plane. "
        "No fastener intrinsic inertia, holes, bosses, fillets, joint hardware partition, stiffness or coupled dynamics verified.",
        candidates=rows))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
