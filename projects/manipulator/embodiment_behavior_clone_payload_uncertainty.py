"""Identify a wall from one shared-start reading with an uncertain TCP mass."""
from fractions import Fraction
import json
import numpy as np
from core.assembly import gravity_vector, position_jacobian
from . import embodiment_behavior_clone_single_reading as single

fb=single.fb
SOURCE="embodiment-behavior-clone-single-reading-v1.json"
SOURCE_SHA="721b604e160b1ec784bf9e872ea2c41d5fa1524bb0bdb4d663d68bf9d0f59d82"


def intervals(delta,slope,error):
    """Per-channel constraints on mass(2 mm) minus mass(3 mm) for overlapping error boxes."""
    e=Fraction(error)
    if e<0:
        raise ValueError("Expected nonnegative torque uncertainty")
    if len(delta)!=len(slope) or not len(delta):
        raise ValueError("Expected paired sensitivity and torque channels")
    bands=[]
    for d,s in zip(map(Fraction,delta),map(Fraction,slope),strict=True):
        if not s:
            if abs(d)>2*e:
                return None
            continue
        bands.append(sorted(((d-2*e)/s,(d+2*e)/s)))
    if not bands:
        return (None,None)
    lo=max(b[0] for b in bands)
    hi=min(b[1] for b in bands)
    return (lo,hi) if lo<=hi else None


def screen(raw,centers,slope,offset,nominal,error,radius=None):
    if offset is None:
        return dict(status="unknown_offsets",selected_wall_mm=None)
    if (not np.isfinite([nominal,error]).all() or min(nominal,error)<0 or not len(raw)
            or not np.isfinite([raw,slope,offset,*centers.values()]).all()):
        raise ValueError("Expected finite channels and nonnegative mass and error")
    if radius is not None and (not np.isfinite(radius) or radius<0):
        raise ValueError("Expected a finite nonnegative radius")
    possible=[]
    for wall,center in centers.items():
        lower=max(0.,nominal-radius) if radius is not None else 0.
        upper=nominal+radius if radius is not None else np.inf
        for y,c,s,o in zip(raw,center,slope,offset,strict=True):
            residual=y-o-c
            pad=error+8*np.finfo(float).eps*max(1.,abs(y),abs(c))
            if s==0:
                if abs(residual)>pad:
                    lower,upper=1.,0.
                    break
                continue
            a,b=sorted((nominal+(residual-pad)/s,nominal+(residual+pad)/s))
            lower,upper=max(lower,a),min(upper,b)
        if lower<=upper:
            possible.append(wall)
    return dict(status="selected" if len(possible)==1 else "ambiguous" if possible else "inconsistent",
                candidates=possible,selected_wall_mm=possible[0] if len(possible)==1 else None)


def study():
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    arm=single.access.loaded.model.source.matched.inputs()[-2]
    q=parent["q_rad"]
    s=(-position_jacobian(arm,q).T@gravity_vector())[1:3]
    centers={w:np.array(parent["holding_torque_nm_by_wall"][str(w)])[1:3] for w in (2,3)}
    offset=np.array(parent["calibrated_offsets_nm"])
    nominal=parent["payload_kg"]
    e=parent["error_nm"]
    names=parent["channels"]
    rows={}
    for label,indices in ((names[0],[0]),(names[1],[1]),("both",[0,1])):
        p={w:c[indices] for w,c in centers.items()}
        slope=s[indices]
        d=[Fraction(float(b))-Fraction(float(a)) for a,b in zip(p[2],p[3])]
        bands=intervals(d,slope,e)
        case=dict(per_channel_overlap_mass_difference_kg=[
            list(map(float,intervals([x],[v],e))) for x,v in zip(d,slope)],
            first_ambiguous_radius_kg=None,witness=None)
        if bands is not None:
            lo,hi=bands
            z=lo if lo>0 else hi if hi<0 else Fraction(0)
            span=abs(z)
            n=Fraction(nominal)
            radius=span/2 if span<=2*n else span-n
            lower=max(Fraction(0),n-radius)
            m2,m3=(lower+span,lower) if z>=0 else (lower,lower+span)
            raw=.5*(p[2]+slope*(float(m2)-nominal)+p[3]+slope*(float(m3)-nominal))+offset[indices]
            case.update(first_ambiguous_radius_kg=float(radius),witness=dict(mass_2mm_kg=float(m2),mass_3mm_kg=float(m3),
                raw_nm=raw.tolist(),at_limit=screen(raw,p,slope,offset[indices],nominal,e,float(radius)),
                one_mg_below=screen(raw,p,slope,offset[indices],nominal,e,float(radius)-1e-6)))
        case["unrestricted_mass_examples"]={str(w):screen(p[w]+offset[indices],p,slope,offset[indices],nominal,e) for w in p}
        rows[label]=case
    return fb.bc.seal(dict(schema="daedalus.bc_payload_uncertainty.v1",source_sha256=SOURCE_SHA,q_rad=q,
        nominal_payload_kg=nominal,per_channel_bound_nm=e,sensitivity_nm_per_kg=s.tolist(),screens=rows,
        unknown_offsets_control=screen(centers[2]+offset,centers,s,None,nominal,e),
        scope="Known load point, orientation and calibrated offsets. Each competing wall hypothesis may explain "
        "the reading with a different nonnegative mass in the same nominal +/- radius band. Within each model "
        "one mass must explain all observed channels. Interval endpoints are inclusive, so a finite threshold "
        "is the first ambiguity, not a passing radius. Empty intersection rules out overlap for every "
        "nonnegative mass in this ideal static model; hardware load capacity and sensor validity unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
