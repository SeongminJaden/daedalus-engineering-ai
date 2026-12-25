"""Audit sealed choices against observed feasible evaluation alternatives with censored regret."""
import json
import math
from . import embodiment_cube_drive_dataset as dataset

ARCHIVE = dataset.ARCHIVE.with_name("embodiment-cube-drive-regret-v1.json")
SHA = "2354f7fdfbfced6869cc493c89028b1ca21262502822d22914322ab243c1ae6d"


def excess(observed, limit):
    if observed is None or not math.isfinite(observed):
        return None
    return max(0., observed-limit)


def evaluate(episode, budget):
    inputs = episode["inputs"]
    marks = episode["outputs"]["marks"]
    if len(marks)!=len(inputs["goals_m"]) or not marks:
        raise ValueError("Unexpected mark roster")
    mass = excess(inputs["mass_kg"],budget["mass_kg"])
    failed = mass is not None and mass>0
    unknown = mass is None
    violations = []
    for mark in marks:
        status = mark["status"]
        torque = excess(mark["peak_requested_nm"],budget["requested_torque_nm"])
        stress = excess(mark["peak_stress_pa"],budget["stress_pa"])
        failed |= status in {"failed","abstained","blocked","ik_failed"} or any(v is not None and v>0 for v in (torque,stress))
        unknown |= status!="passed" or torque is None or stress is None
        gates = mark["physical_gates"]
        if status=="passed":
            unknown |= gates is None or set(gates)!=dataset.selection.GATES or any(v is None for v in gates.values())
            failed |= gates is not None and any(v is False for v in gates.values())
        violations.append(dict(status=status,trace_sha256=mark["trace_sha256"],
                               requested_torque_excess_nm=torque,stress_excess_pa=stress))
    return dict(status="ineligible" if failed else "unassessed" if unknown else "eligible",
                mass_kg=inputs["mass_kg"],mass_excess_kg=mass,marks=violations)


def compare(episodes, chosen_id, budget):
    results = {e["id"]:evaluate(e,budget) for e in episodes}
    if len(results)!=len(episodes) or chosen_id is not None and chosen_id not in results:
        raise ValueError("Duplicate or unmatched evaluation episode")
    feasible = [i for i,r in results.items() if r["status"]=="eligible"]
    unknown = [i for i,r in results.items() if r["status"]=="unassessed"]
    optimum = min((results[i]["mass_kg"] for i in feasible),default=None)
    lightest = sorted(i for i in feasible if results[i]["mass_kg"]==optimum)
    chosen = results.get(chosen_id)
    regret = None
    if chosen is None:
        status = "no_development_choice"
    elif chosen["status"]=="unassessed":
        status = "chosen_evidence_incomplete"
    elif chosen["status"]=="ineligible":
        status = ("feasible_alternative_observed" if feasible else
                  "alternatives_incomplete" if unknown else "no_feasible_alternative")
    elif unknown:
        status = "oracle_incomplete"
    else:
        regret = chosen["mass_kg"]-optimum
        status = "comparable"
    return dict(chosen_evaluation_id=chosen_id,evaluation=results,eligible_ids=sorted(feasible),
                unknown_ids=sorted(unknown),observed_minimum_mass_kg=optimum,
                minimum_mass_ties=lightest,comparison=status,mass_regret_kg=regret)


def audit():
    data = dataset.source.radial.previous.pinned(dataset.ARCHIVE,SHA)
    counts = dataset.validate(data)
    dev = {e["id"]:e for e in data["episodes"] if e["role"]=="reused_selection_development"}
    evaluation = [e for e in data["episodes"] if e["role"]=="previously_observed_evaluation"]
    decisions = {}
    for choice in data["choices"]:
        x, y = choice["inputs"], choice["outputs"]
        if set(x["development_episode_ids"])!=set(dev):
            raise ValueError("Development choice scope changed")
        chosen = y["chosen_development_episode"]
        # Freeze the choice before inspecting its evaluation counterpart or hindsight alternatives.
        chosen_id = None
        if chosen is not None:
            fields = ("drive","policy_sha256","arm_sha256","start_sha256")
            matched = [e["id"] for e in evaluation if all(e["inputs"][k]==dev[chosen]["inputs"][k] for k in fields)]
            if len(matched)!=1:
                raise ValueError("Missing unique evaluation counterpart")
            chosen_id, = matched
        if chosen_id!=y["evaluation_episode"]:
            raise ValueError("Evaluation substituted a different development choice")
        score = compare(evaluation,chosen_id,x["budgets"])
        if chosen_id and score["evaluation"][chosen_id]["status"]!=y["evaluation_score"]["status"]:
            raise ValueError("Selected candidate score does not reproduce")
        decisions[x["scenario"]] = dict(choice_id=choice["id"],development_choice=chosen,budgets=x["budgets"],**score)
    return dict(schema="daedalus.cube_drive_regret.v1",dataset_sha256=SHA,selector_sha256=data["selector_sha256"],
                selection_sha256=data["selection_sha256"],counts=counts,
                evaluation_group=evaluation[0]["group_sha256"],evaluation_role=evaluation[0]["role"],
                candidates={e["id"]:{k:e["inputs"][k] for k in ("drive","policy","policy_sha256","start_sha256")}
                            for e in evaluation},decisions=decisions)


if __name__=="__main__":
    print(dataset.encoded(audit()),end="")
