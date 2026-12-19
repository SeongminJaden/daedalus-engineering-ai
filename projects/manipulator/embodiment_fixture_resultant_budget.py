"""Common rotational stiffness for a simultaneous transverse force vector."""
from fractions import Fraction
import json
import math
import struct

from .embodiment_fixture_stiffness_budget import SOURCE, PLANES, frozen


def solve(length, rigid, forces, budget):
    if (set(rigid)!=set(PLANES) or set(forces)!=set(PLANES) or length<=0 or budget<0
            or not all(math.isfinite(v) for v in (length,budget,*forces.values(),*rigid.values()))
            or min(rigid.values())<0):
        raise ValueError("Expected signed finite transverse forces and valid geometry and budget")
    f=[Fraction(forces[p]) for p in PLANES]
    c=[Fraction(rigid[p]) for p in PLANES]
    limit=Fraction(budget)**2
    def evaluate(root):
        components=[fi*(ci+root) for fi,ci in zip(f,c)]
        return components,sum(d*d for d in components)
    floor_vec,floor=evaluate(0)
    report=dict(forces_n=forces,budget_m=budget,rigid_displacement_m=[float(d) for d in floor_vec],
                rigid_resultant_m=math.hypot(*floor_vec),minimum_common_stiffness_nm_rad=None)
    if not any(f):
        return dict(report,status="no_load")
    if floor>=limit:
        return dict(report,status="rigid_only" if floor==limit else "infeasible")
    length_sq=Fraction(length)**2
    def stiffness(bits):
        return struct.unpack(">d",struct.pack(">Q",bits))[0]
    def passes(bits):
        return evaluate(length_sq/Fraction(stiffness(bits)))[1]<=limit
    # Positive finite IEEE doubles are ordered by their unsigned bit patterns.
    lo,hi=0,0x7fefffffffffffff
    if not passes(hi):
        return dict(report,status="beyond_finite_float_range")
    while hi-lo>1:
        mid=(lo+hi)//2
        if passes(mid):
            hi=mid
        else:
            lo=mid
    k=stiffness(hi)
    components,_=evaluate(length_sq/Fraction(k))
    report.update(status="finite",minimum_common_stiffness_nm_rad=k,
                  displacement_m=[float(d) for d in components],resultant_m=math.hypot(*components),
                  previous_float_nm_rad=stiffness(lo),previous_float_passes=bool(lo and passes(lo)))
    return report


def study():
    source=frozen("embodiment-fixture-joint-compliance-v1.json",SOURCE)
    clamp,=(r for r in source["cases"] if r["root_model"]=="rigid")
    rigid={p:r["total_m_per_n"] for p,r in clamp["planes"].items()}
    cases={}
    for name,fy,fz,b in (("simultaneous",10.,-10.,1e-6),("single_z",0.,10.,1e-6),
                         ("too_tight",10.,-10.,.55e-6),("rigid_boundary",0.,-1.,rigid["deflection_z"])):
        cases[name]=solve(source["length_m"],rigid,dict(zip(PLANES,(fy,fz))),b)
    return dict(schema="daedalus.fixture_resultant_budget.v1",source_sha256=SOURCE,design_sha256=source["design_sha256"],
                component_order=list(PLANES),cases=cases,scope="Simultaneous signed transverse tip forces in two independent "
                "principal planes. Euclidean tip translation under equal dimensional rotational stiffness; fixed root translation. "
                "Exact squared-displacement comparison on binary input values. Quasi-static, without cross-axis coupling.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
