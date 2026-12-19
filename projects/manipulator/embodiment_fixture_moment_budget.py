"""Time-paired distal transverse wrench compliance under a common rotational spring."""
from fractions import Fraction as Q
import json
import math
import struct
import numpy as np

from .embodiment_fixture_trace_budget import CANDIDATE_SHA,SOURCE,PLANES,ROOT,frozen,frozen_arms,load_spec,loads

FORCE_SHA="1782d1ba9101a3fca801effc19ec8f053d62d4c9ad9e622028aac1f4671c3fc0"
MAX=0x7fefffffffffffff


def value(bits):
    return struct.unpack(">d",struct.pack(">Q",bits))[0]


def coefficients(length, plane, force, moment):
    # A positive Mz produces positive y displacement; positive My produces negative z.
    bending_moments=(moment[2],-moment[1])
    a=[]; b=[]
    for name,f,m in zip(PLANES,force[1:],bending_moments,strict=True):
        a.append(plane[name]["total_m_per_n"]*f + 1.5*plane[name]["bending_m_per_n"]*m/length)
        b.append(length*(length*f+m))
    return a,b


def bounds(a,b,budget):
    """Solve ||a+b/K|| <= budget for representable positive K, keeping both ends."""
    a,b=list(map(Q,a)),list(map(Q,b))
    A=sum(t*t for t in a)-Q(budget)**2
    B=2*sum(x*y for x,y in zip(a,b,strict=True))
    C=sum(t*t for t in b)
    def passes(bits):
        k=Q(value(bits))
        return (A*k+B)*k+C<=0
    # Convex quadratic in K when A>0; locate its minimum before either bisection.
    anchor=MAX
    if A>0:
        if B>=0:
            return None
        vertex=min(-B/(2*A),Q(value(MAX)))
        near=struct.unpack(">Q",struct.pack(">d",float(vertex)))[0]
        anchor=next((i for i in (near,near-1,near+1) if 1<=i<=MAX and passes(i)),0)
    if not anchor or not passes(anchor):
        return None
    lo,hi=0,anchor
    while hi-lo>1:
        mid=(hi+lo)//2
        if passes(mid): hi=mid
        else: lo=mid
    first=hi
    if passes(MAX):
        return first,MAX
    lo,hi=anchor,MAX
    while hi-lo>1:
        mid=(hi+lo)//2
        if passes(mid): lo=mid
        else: hi=mid
    return first,lo


def study():
    trace=frozen("embodiment-fixture-tracked-load-v1.json",CANDIDATE_SHA)
    old=frozen("embodiment-fixture-trace-budget-v1.json",FORCE_SHA)
    src=frozen("embodiment-fixture-joint-compliance-v1.json",SOURCE)
    plane=next(r["planes"] for r in src["cases"] if r["root_model"]=="rigid")
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    choice,arm=next((c,a) for r,c,a in frozen_arms() if r==trace["role"])
    if not choice["design_sha256"]==trace["design_sha256"]==src["design_sha256"]==old["design_sha256"]:
        raise ValueError("Mismatched design")
    rows=[]
    for state in trace["states"]:
        q,v,acc=(np.array(state[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        wrench=loads(arm,q,v,acc,trace["physical_payload_kg"],spec["controller"]["known_payload_center_tool_m"])
        force,moment=wrench["distal_force_n"],wrench["distal_tip_moment_nm"]
        a,b=coefficients(src["length_m"],plane,force,moment)
        rows.append((bounds(a,b,old["budget_m"]),dict(tick=state["tick"],time_s=state["time_s"],
                     force_n=force,tip_moment_nm=moment,rigid_displacement_m=a,root_coefficient_nm2=b)))
    periods={}
    for name,group in (("transfer",rows[:384]),("hold",rows[384:]),("entire_trace",rows)):
        rigid_pass=all(sum(Q(v)**2 for v in r["rigid_displacement_m"])<=Q(old["budget_m"])**2 for _,r in group)
        missing=next((w for interval,w in group if interval is None),None)
        prior=old["periods"][name]["paired"]["result"]["minimum_common_stiffness_nm_rad"]
        record=dict(rigid_pass=rigid_pass,force_only_nm_rad=prior,sample_count=len(group))
        if missing is not None:
            record.update(status="no_finite_solution",witness=missing)
        else:
            low,w=max(group,key=lambda row:row[0][0])
            high,z=min(group,key=lambda row:row[0][1])
            ok=low[0]<=high[1]
            record.update(status="finite" if ok else "empty_intersection",lower_witness=w,
                          upper_witness=z if high[1]!=MAX else None,
                          minimum_nm_rad=value(low[0]) if ok else None,maximum_nm_rad=value(high[1]) if ok and high[1]!=MAX else None,
                          increase_over_force_only_nm_rad=value(low[0])-prior if ok else None)
        periods[name]=record
    return dict(schema="daedalus.fixture_moment_budget.v1",trace_source_sha256=CANDIDATE_SHA,force_source_sha256=FORCE_SHA,
                budget_m=old["budget_m"],periods=periods,scope="Signed local tip bending moments and transverse forces "
                "from the same distal wrench. Superposed linear bending, shear from transverse force, and root rotation. "
                "Excludes forearm body loads, axial force, torsion and dynamic flexibility. Bounds use rounded model "
                "coefficients and exact quadratic comparisons over positive finite stiffness values.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
