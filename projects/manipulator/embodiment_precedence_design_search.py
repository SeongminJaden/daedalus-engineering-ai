"""Choose an arm, strategy and observed two-mark order subject to caller precedence."""
import json
import math
from . import embodiment_grating_schedule_choice as archive

FORWARD=("embodiment-high-to-lattice-v1.json","b9a9f82652072fc89fbdaef14093f60480c60e169233eda3451c25eca5b210bc")
REVERSE=("embodiment-lattice-to-high-v1.json","a37f32395d51e6053b85d5000ea7fecdc8236f576d6172d174b1cc6b9761fb06")
CHAIN=("embodiment-micrometer-chain-choice-v1.json","500721be351308782da6a2cdfe2869e1c92b3536ef16a9f755e0ebdbad7f4df9")
ORDERS=("high_then_lattice","lattice_then_high")


def inventory():
    f,r,c=[archive.read(archive.ROOT,s) for s in (FORWARD,REVERSE,CHAIN)]
    p,q=f["protocol"],r["protocol"]
    if (p["goals_m"]!=q["goals_m"][::-1] or p["ticks"]!=q["ticks"] or p["ticks"]!=[64,64]
            or any(p[k]!=q[k] for k in ("rates_hz","payload_kg","caps","limits"))
            or c["sources"].get(REVERSE[0])!=REVERSE[1]):
        raise ValueError("Incompatible route registration")
    plans=[]
    data=c["evidence"]
    for wall,arm in data["designs"].items():
        def matched(doc):
            row,=(row for row in doc["rows"] if row["start"]["identity"]==arm["identity"])
            return row
        a,b=matched(f),matched(r)
        if a["start"]!=b["start"]:
            raise ValueError("Different initial releases")
        adapted=arm["policies"][data["models"]["isotropic"]]
        if adapted["lattice"]["trace"]!=b["branches"]["combined"]["first"]["trace"]:
            raise ValueError("Adapter has a different entry")
        def add(order,method,model,legs):
            plans.append(dict(wall_mm=wall,mass_kg=arm["identity"]["mass_kg"],arm=arm["identity"]["arm_sha256"],
                              release=a["start"]["release_sha256"],order=order,method=method,model=model,legs=legs))
        for label,key in (("frozen","model_sha256"),("combined","combined_model_sha256")):
            fb,rb=a["branches"][label],b["branches"][label]
            if fb["second_physical_passed"] is not None or fb["execution"] is not None:
                raise ValueError("Forward suffix evidence changed")
            add(ORDERS[0],label,p[key],[fb["first"],dict(status=fb["second_status"],passed=None,trace=None,measured=None)])
            add(ORDERS[1],label,p[key],[rb["first"],rb["second"]])
        add(ORDERS[0],"combined_entry_isotropic_suffix",data["models"]["isotropic"],None)
        add(ORDERS[1],"combined_entry_isotropic_suffix",data["models"]["isotropic"],[adapted["lattice"],adapted["high"]])
    return plans


def choose(plans,orders,deadline_s,stress_pa,torque_nm=3.7):
    if not orders or set(orders)-set(ORDERS) or any(not math.isfinite(v) or v<=0 for v in (deadline_s,stress_pa,torque_nm)):
        raise ValueError("Invalid precedence or budgets")
    feasible=[]
    rows=[]
    for i,p in enumerate(plans):
        legs=p["legs"] or []
        reasons=[]
        if p["order"] not in orders:
            reasons.append("precedence")
        if deadline_s<4:
            reasons.append("deadline")
        if len(legs)!=2:
            reasons.append("unassessed_route")
        for leg in legs:
            m=leg.get("measured") or {}
            if leg.get("passed") is not True:
                reasons.append(leg["status"])
            elif not leg.get("trace"):
                reasons.append("missing_trace")
            elif not all(math.isfinite(m.get(k,math.nan)) for k in ("stress_pa","requested_nm")):
                reasons.append("missing_metrics")
            else:
                if m["stress_pa"]>stress_pa:
                    reasons.append("stress")
                if m["requested_nm"]>torque_nm:
                    reasons.append("torque")
        rows.append(dict(plan=i,reasons=reasons))
        if not reasons:
            feasible.append((p["mass_kg"],p["wall_mm"],p["order"],p["method"],i))
    return dict(allowed_orders=orders,route_deadline_s=deadline_s,stress_cap_pa=stress_pa,torque_cap_nm=torque_nm,
                selected_plan=min(feasible)[-1] if feasible else None, assessments=rows)


def report():
    plans=inventory()
    return dict(schema="daedalus.precedence_design_search.v1",sources=dict((FORWARD,REVERSE,CHAIN)),plans=plans,
                decisions={name:choose(plans,orders,deadline,cap) for name,orders,deadline,cap in (
                    ("mandatory_high_first",[ORDERS[0]],4,92000),("unordered",ORDERS,4,92000),
                    ("unordered_reserve",ORDERS,4,91500),("short_deadline",ORDERS,3.9,92000))},
                scope="Retrospective co-design on the same two tasks. A caller may allow either permutation only for unordered work. "
                      "Achieved-state suffix evidence is specific to order and strategy. Starts, models and simulator are shared; "
                      "no new commissioning, physical arm swap or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
