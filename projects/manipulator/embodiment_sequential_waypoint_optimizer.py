"""Bounded automatic adjustment of one planner waypoint, followed by hollow-stock CAD checks."""
import json
import numpy as np
from scipy.optimize import minimize
from core.assembly import forward_kinematics
from . import embodiment_sequential_early_waypoint as prior

SOURCE_SHA = "85eb06132596098bdb5e5690e4335e1a52996fbb93739c1cfde957d8d24811d6"
SOURCE_PATH = prior.SOURCE_PATH.with_name("embodiment-sequential-early-waypoint-v1.json")
PAIR = ("base_column","forearm")
BOUNDS = ((-.20,.20),(-.20,.20))
MAX_EVAL = 72


def walls(link):
    """Four boxes whose union is the hollow prism, with its proximal face at x=0."""
    sec=link.genome.section
    x,y,z=np.array([link.length_m,sec.outer_height_m,sec.outer_width_m])/2
    w=sec.wall_thickness_m
    return (np.array([[x,y-w/2,0],[x,-y+w/2,0],[x,0,z-w/2],[x,0,-z+w/2]]),
            np.array([[x,w/2,z],[x,w/2,z],[x,y-w,w/2],[x,y-w,w/2]]))


def sat_gap(poses, boxes):
    """Smallest of 16 wall-pair signed SAT margins, in metres; piecewise analytic."""
    (a,b)=poses
    ra,rb=a[:3,:3],b[:3,:3]
    ca,ha=boxes[0]
    cb,hb=boxes[1]
    centers=(cb@rb.T+b[:3,3])[None,:,:]-(ca@ra.T+a[:3,3])[:,None,:]
    cross=np.cross(ra.T[:,None,:],rb.T[None,:,:]).reshape(-1,3)
    norms=np.linalg.norm(cross,axis=1)
    ok=norms>1e-8
    axes=np.vstack((ra.T,rb.T,cross[ok]/norms[ok,None]))
    margins=np.abs(centers@axes.T)-(ha@np.abs(axes@ra).T)[:,None,:]-(hb@np.abs(axes@rb).T)[None,:,:]
    return float(np.min(np.max(margins,axis=2)))


def audit():
    parent=prior.prior.prior.prior.parent
    old=parent.dynamics.paired.bundle.pinned(SOURCE_PATH,SOURCE_SHA)
    best,=[c for c in old["cases"] if c["extra_shoulder_elbow_rad"]==[.125,-.125]]
    original=[old["states"][k]["q_rad"] for k in best["state_ids"]]
    arm=parent.stock._changed_forearm_length(parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    design=parent.digest(arm.model_dump(mode="json"))
    if design!=old["identities"]["plant"]:
        raise ValueError("Plant identity mismatch")
    box=[walls(arm.link(n)) for n in PAIR]
    def path(delta, factor):
        early=np.array(original[6])
        early[1:3]+=delta
        return (np.linspace(original[0],early,3*factor,endpoint=False).tolist()+
                np.linspace(early,original[16],5*factor,endpoint=False).tolist()+original[16:])

    evaluations=[]
    def objective(delta):
        values=[]
        for q in path(delta,2)[1:16]:
            if not arm.within_limits(q,tol=0.):
                evaluations.append(dict(delta_rad=delta.tolist(),minimum_gap_m=None))
                return 1.
            frames=forward_kinematics(arm,q).link_transforms
            values.append(sat_gap([frames[n] for n in PAIR],box))
        gap=min(values)
        evaluations.append(dict(delta_rad=delta.tolist(),minimum_gap_m=gap))
        return -gap

    fit=minimize(objective,[0.,0.],method="Nelder-Mead",bounds=BOUNDS,
                 options=dict(initial_simplex=[[0.,0.],[.04,0.],[0.,.04]],maxiter=55,maxfev=MAX_EVAL,
                              xatol=1e-5,fatol=1e-7))
    winner=max((e for e in evaluations if e["minimum_gap_m"] is not None),key=lambda e:e["minimum_gap_m"])
    states={}
    def verify(delta,factor):
        grid=[i/factor for i in range(8*factor)]+list(range(8,33))
        keys=[]
        for q in path(delta,factor):
            key=parent.digest([design,q])
            keys.append(key)
            if key in states:
                continue
            if key in old["states"]:
                states[key]=old["states"][key]
                continue
            valid=arm.within_limits(q,tol=0.)
            pairs=None
            if valid:
                pairs=[{k:v for k,v in p.items() if k!="adjacent"} for p in
                       parent.stock.geometry.contacts(arm,q,kernel) if not p["adjacent"]]
            states[key]=dict(q_rad=q,within_limits=valid,pairs=pairs)
        failures=[u for u,k in zip(grid,keys,strict=True) if not states[k]["within_limits"] or
                  any(p["status"]!="positive_gap" for p in states[k]["pairs"])]
        return dict(grid=grid,keys=keys,failed_indices=failures,passes=not failures)
    kernel=parent.stock.geometry.cad.require_kernel()
    # Reserve the interleaved quarter-index observations for CAD verification.
    checks={name:verify(d,4) for name,d in (("unmodified",[0.,0.]),("optimizer",winner["delta_rad"]))}
    return dict(schema="daedalus.sequential_waypoint_optimizer.v1",source_sha256=SOURCE_SHA,
                identities=old["identities"],route=old["route"],policy_requests_sha256=old["policy_requests_sha256"],
                bounds_rad=BOUNDS,solver="bounded Nelder-Mead",iterations=fit.nit,termination=fit.message,
                evaluations=evaluations,selected=winner,checks=checks,states=states)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
