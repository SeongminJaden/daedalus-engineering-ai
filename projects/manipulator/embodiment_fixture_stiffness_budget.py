"""Inverse root stiffness for independent, axis-aligned static tip-force cases."""
from fractions import Fraction
import json
import math

from .embodiment_fixture_wrench import frozen

SOURCE = "1722f56ee9b57324d402a84033f4a70906a1108a2fbace9d097a8d44a48e0ca2"
PLANES = ("deflection_y", "deflection_z")


def solve(length, rigid, forces, budgets):
    if any(set(data) != set(PLANES) for data in (rigid, forces, budgets)):
        raise ValueError("Both bending planes are required")
    if not all(math.isfinite(v) and v >= 0 for v in [length,*rigid.values(),*forces.values(),*budgets.values()]) or length == 0:
        raise ValueError("Expected positive length and finite nonnegative magnitudes")
    rows, required = {}, {}
    for p in PLANES:
        force = Fraction(forces[p])
        floor = force*Fraction(rigid[p])
        remaining = Fraction(budgets[p])-floor
        term = force*Fraction(length)**2
        minimum = None
        if remaining < 0:
            status = "infeasible"
        elif force == 0:
            status = "no_load"
        elif remaining == 0:
            status = "rigid_only"
        else:
            status = "finite"
            required[p] = term/remaining
            minimum = float(required[p])
            if Fraction(minimum) < required[p]:
                minimum = math.nextafter(minimum,math.inf)
        rows[p] = dict(status=status,force_n=forces[p],budget_m=budgets[p],rigid_floor_m=float(floor),
                       minimum_stiffness_nm_rad=minimum)
    statuses = {v["status"] for v in rows.values()}
    status = next((s for s in ("infeasible","rigid_only","finite") if s in statuses),"no_load")
    common = None
    if status=="finite":
        bind = [p for p,v in required.items() if v==max(required.values())]
        common = rows[bind[0]]["minimum_stiffness_nm_rad"]
    else:
        bind = [p for p in PLANES if rows[p]["status"]==status]
    for p,row in rows.items():
        if common is not None:
            actual = Fraction(forces[p])*(Fraction(rigid[p])+Fraction(length)**2/Fraction(common))
            margin = Fraction(budgets[p])-actual
            if margin < 0:
                raise ArithmeticError("Common stiffness failed forward evaluation")
            row.update(displacement_m=float(actual),margin_m=float(margin))
    return dict(status=status,minimum_common_stiffness_nm_rad=common,governing_planes=bind,planes=rows)


def study():
    src=frozen("embodiment-fixture-joint-compliance-v1.json",SOURCE)
    clamp,=(r for r in src["cases"] if r["root_model"]=="rigid")
    rigid={p:v["total_m_per_n"] for p,v in clamp["planes"].items()}
    cases={}
    for name,f,b in (("ten_newtons_one_micrometre",10.,1e-6),("one_newton_rigid_boundary",1.,max(rigid.values())),
                     ("ten_newtons_tight_budget",10.,.4e-6)):
        cases[name]=solve(src["length_m"],rigid,dict.fromkeys(PLANES,f),dict.fromkeys(PLANES,b))
    return dict(schema="daedalus.fixture_stiffness_budget.v1",source_sha256=SOURCE,design_sha256=src["design_sha256"],
                cases=cases,scope="Illustrative independent transverse tip force magnitudes and displacement budgets. "
                "The same rotational stiffness must satisfy both principal planes. No simultaneous resultant-motion "
                "or dynamic requirement. Arithmetic uses exact ratios of the supplied binary floating point inputs "
                "and rounds finite minimum stiffness upward before replay.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
