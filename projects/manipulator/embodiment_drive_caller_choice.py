"""Choose a supported drive under caller caps and bound the effect of missing policy runs."""
import argparse
import math

from . import embodiment_drive_budget_boundaries as boundary

SOURCE=("embodiment-drive-budget-boundaries-v1.json",
        "f26f02686bac05c7dcc54a57706c0b171189cce940e876a72a1ed4bc7849996f")
EXAMPLES={"mid_torque":(1.30,3.60,92000.),"light_mass":(1.20,3.70,92000.),
          "unobserved_only":(1.20,3.60,92000.),"below_all_masses":(1.15,3.70,92000.)}


def choose(requirements,caps):
    if set(caps)!=set(boundary.AXES) or any(isinstance(v,bool) or not isinstance(v,(int,float))
            or not math.isfinite(v) or v<=0 for v in caps.values()):
        raise ValueError("Supply three positive finite numeric caps in kg, N·m and Pa")
    scored=boundary.inspect(requirements,caps)
    chosen=scored["lightest_observed"]
    unknown=sorted(k for k,s in scored["scores"].items() if s["status"]=="unassessed")
    masses={k:r["required"]["mass_kg"] for k,r in requirements.items()}
    if chosen is None:
        status="abstain_incomplete" if unknown else "no_feasible_candidate"
        lighter,ties=[],[]
        optimum=None
        regret=None
    else:
        lighter=[k for k in unknown if masses[k]<masses[chosen]]
        ties=[k for k in unknown if masses[k]==masses[chosen]]
        lower=min(masses[k] for k in [chosen,*lighter])
        optimum=[lower,masses[chosen]]
        regret=[0.,masses[chosen]-lower]
        status="observed_choice_lighter_unresolved" if lighter else "minimum_mass_established"
    return dict(decision=status,chosen=chosen,caps=caps,eligible=scored["eligible"],candidate_scores=scored["scores"],
                unassessed=unknown,unassessed_lighter=lighter,unassessed_equal_mass=ties,
                optimal_mass_bounds_kg=optimum,chosen_mass_regret_bounds_kg=regret)


def audit(requests=None):
    source=boundary.dataset.pinned(SOURCE)
    doc=boundary.dataset.pinned(boundary.SOURCE)
    if (source["source"]!=dict([boundary.SOURCE]) or source["decision_seal"]!=doc["selection"]["seal_sha256"]
            or source["evaluation_groups"]!={k:v["group_id"] for k,v in doc["evaluation"]["families"].items()}):
        raise ValueError("Different selection seal or evaluation cohort")
    rows={k:boundary.requirements(k,identity,doc["evaluation"]) for k,identity in doc["selection"]["candidates"].items()}
    if rows!=source["requirements"]:
        raise ValueError("Requirement does not match its mark witnesses")
    if requests is None:
        requests={k:dict(zip(boundary.AXES,caps,strict=True)) for k,caps in EXAMPLES.items()}
    body=dict(schema="daedalus.drive_caller_choice.v1",sources=dict([SOURCE,boundary.SOURCE]),
              groups=source["evaluation_groups"],requirements=rows,
              decisions={k:choose(rows,caps) for k,caps in requests.items()},
              scope="Retrospective choice using both recorded fixture families as design evidence. The two unmeasured "
                    "frozen-policy modes have known masses. No fitting, independent validation, or changed-plant simulation.")
    return dict(body=body,sha256=boundary.dataset.digest(body))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caps",type=float,nargs=3,metavar=("MASS_KG","TORQUE_NM","STRESS_PA"),
                        help="inclusive combined mass, peak requested joint torque and peak root stress")
    args=parser.parse_args()
    scenarios=None if args.caps is None else {"caller":dict(zip(boundary.AXES,args.caps,strict=True))}
    print(boundary.dataset.io.prior.encoded(audit(scenarios)),end="")
