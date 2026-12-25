"""Select fixed wall-policy combinations for explicit offset-datum target sets and demand limits."""
import argparse
import hashlib
import json

from optimization.multi_objective.pareto import non_dominated_mask
from . import embodiment_radial_vertical_wall_entry_decision as entry

PINS = {"radial-lateral-adaptation":"03fd3a8d9202453a09039b66bc10c82acd9d0d819c8083756c817706e6c4ef84",
        "radial-seam-gauge":"8d2ada5ba8786e284ef868ec75576f7194cb1cc6cb81c09a7194608546bcbda3"}
SITES=("lateral","off_axis")
MEASURES=("mass_kg","error_m","stress_pa","torque_nm")
GATES={"completed","displacement_m","stock","stress_pa","tracking","unclipped"}


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def evaluate(data, donor, required, caps):
    if not required or len(set(required))!=len(required) or set(required)-set(SITES):
        raise ValueError("Expected distinct registered target names")
    if set(caps)!=set(MEASURES) or any(x is not None and not entry.numeric(x) for x in caps.values()):
        raise ValueError("Invalid scenario limits")
    goals=data["heldout_task"]["independent_sites_m"]
    if (data["heldout_task"]["split"]!="authored_held_out" or len(goals)!=2
            or digest(data["heldout_task"])!=data["heldout_task_sha256"]
            or data["adapted_model"]["base_sha256"]!=donor["model_sha256"]
            or digest(data["adapted_model"])!=data["adapted_model_sha256"]
            or data["development_split"]!="reused_development" or data["training"]["split"]!="train"
            or digest(data["training"])!=data["adapted_model"]["train_sha256"]):
        raise ValueError("Task split or policy lineage mismatch")
    cases=[]
    for wall in ("3.5","4.0"):
        saved=data["evaluation"][wall]
        identity=donor["cases"][wall]
        if (saved["design_sha256"]!=identity["design_sha256"] or digest(identity["start"])!=saved["start_sha256"]
                or saved["hold_trace_sha256"]!=identity["hold_trace_sha256"] or len(saved["sites"])!=2):
            raise ValueError("Design or commissioned start mismatch")
        for policy,model in (("baseline",donor["model_sha256"]),("adapted",data["adapted_model_sha256"])):
            failures,unknown,rows=[],[],[]
            for index,site in enumerate(SITES):
                row=saved["sites"][index][policy]
                goal=goals[index]
                req=row["request"]
                other=saved["sites"][index]["adapted" if policy=="baseline" else "baseline"]["request"]
                if (row["goal_m"]!=goal or req["goal_xyz"]!=goal or req["tool_xyz"]!=other["tool_xyz"]
                        or digest(req)!=row["request_sha256"] or req["model_sha256"]!=model):
                    raise ValueError("Independent paired request mismatch")
                metrics=None
                run=row["run"]
                abstained=row["status"]=="abstained"
                if abstained and (run is not None or row["decision"]["command_m"] is not None or row["ik"] is not None):
                    raise ValueError("Unexpected command or execution on abstention")
                if run is not None:
                    if any(run["start"][k]!=v for k,v in identity["start"].items()) or run["deadline_s"]!=3:
                        raise ValueError("Changed independent execution start or deadline")
                    m=run["metrics"]
                    metrics=dict(error_m=m.get("error_m"),stress_pa=m["peaks"]["stress_pa"].get("stress_pa"),
                                 torque_nm=m.get("peak_requested_nm"))
                rows.append(dict(site=site,required=site in required,status=row["status"],observed=run is not None,
                                 trace_sha256=run["trace_sha256"] if run else None,metrics=metrics,
                                 request_sha256=row["request_sha256"],gates=run["checks"] if run else None))
                if site not in required:
                    continue
                if row["status"] in ("abstained","failed","ik_failed","blocked"):
                    failures.append(site+":"+row["status"])
                elif row["status"]!="passed" or not run:
                    unknown.append(site+":missing_execution")
                if run:
                    for g in sorted(GATES):
                        val=run["checks"].get(g)
                        if val is False:
                            failures.append(site+":"+g)
                        elif val is not True:
                            unknown.append(site+":missing_"+g)
                    for key,value in metrics.items():
                        if not entry.numeric(value):
                            unknown.append(site+":missing_"+key)
                        elif caps[key] is not None and value>caps[key]:
                            failures.append(site+":"+key)
            mass=identity["forearm_mass_kg"]
            if not entry.numeric(mass):
                unknown.append("mass_kg")
            elif caps["mass_kg"] is not None and mass>caps["mass_kg"]:
                failures.append("mass_kg")
            unknown.extend("missing_cap:"+k for k in MEASURES if caps[k] is None)
            eligible=not failures and not unknown
            costs=None
            if eligible:
                costs=dict(mass_kg=mass,**{k:max(r["metrics"][k] for r in rows if r["required"]) for k in MEASURES[1:]})
            cases.append(dict(wall_mm=wall,policy=policy,model_sha256=model,design_sha256=saved["design_sha256"],
                              mass_kg=mass,status="ineligible" if failures else "unknown" if unknown else "eligible",
                              failures=failures,unknown=unknown,sites=rows,objectives=costs))
    eligible=[c for c in cases if c["status"]=="eligible"]
    mask=non_dominated_mask([[c["objectives"][k] for k in MEASURES] for c in eligible]) if eligible else []
    return dict(schema="daedalus.lateral_policy_design_choice.v1",sources=PINS,required_sites=required,caps=caps,
                task=data["heldout_task"],task_sha256=data["heldout_task_sha256"],candidates=cases,
                frontier=[dict(wall_mm=c["wall_mm"],policy=c["policy"]) for c,keep in zip(eligible,mask) if keep],
                scope="Independent 0.5 s trials at two authored targets, with archived commissioned starts")


def audit(required=SITES,**caps):
    docs=[]
    for name,sha in PINS.items():
        raw=entry.SOURCE.with_name(f"embodiment-{name}-v1.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError("Source digest mismatch")
        docs.append(json.loads(raw))
    if set(caps)-set(MEASURES):
        raise ValueError("Unknown cap")
    return evaluate(*docs,required,{k:caps.get(k) for k in MEASURES})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--required",choices=SITES,nargs="+",default=SITES)
    for k in MEASURES:
        p.add_argument("--"+k.replace("_","-"),type=float)
    print(json.dumps(audit(**vars(p.parse_args())),sort_keys=True,separators=(",",":"),allow_nan=False))
