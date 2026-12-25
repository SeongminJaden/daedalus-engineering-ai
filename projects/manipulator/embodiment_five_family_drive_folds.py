"""Evaluate commissioned drive/policy choices with one of five task families withheld."""
from . import embodiment_drive_family_folds as history
from . import embodiment_locking_collar_dataset as collar

encoded = history.pooled.historical.encoded
FAMILIES = dict(history.FAMILIES, locking_collar=2)
DATA_SHA = "7c5d490989ad5d97ad61ea8360b95d1637878cfeaa1b935c679c288d0e1bb2b0"
ARCHIVE = collar.ARCHIVE.with_name("embodiment-five-family-drive-folds-v1.json")


def records():
    pin = history.source.radial.previous.pinned
    prior = pin(history.ARCHIVE, collar.experiment.FOLDS_SHA)
    if history.audit() != prior:
        raise ValueError("Historical source identity or fold mismatch")
    data = pin(collar.ARCHIVE, DATA_SHA)
    collar.validate(data)
    groups = {family: {} for family in FAMILIES}
    task_ids = dict(prior["task_sha256"], locking_collar=data["evaluation_group"])
    if len(set(task_ids.values())) != len(FAMILIES):
        raise ValueError("Overlapping task groups")

    def add(family, key, marks):
        if key in groups[family] or len(marks) != FAMILIES[family]:
            raise ValueError("Duplicate or incomplete episode")
        groups[family][key] = dict(mass_kg=prior["candidates"][key]["mass_kg"],
                                   marks=[{k: m[k] for k in ("status", "trace_sha256", "peak_requested_nm", "peak_stress_pa")}
                                          for m in marks])

    old = pin(history.pooled.historical.ARCHIVE, history.pooled.gasket.HISTORY_SHA)
    for e in old["episodes"]:
        x = e["inputs"]
        add(x["task"], x["drive"] + "/" + x["policy"], e["outputs"]["marks"])
    gasket = pin(history.pooled.gasket.ARCHIVE, history.pooled.GASKET_SHA)
    for key, episode in gasket["episodes"].items():
        add("gasket", key, [dict(m, peak_requested_nm=m["requested_torque_nm"], peak_stress_pa=m["stress_pa"])
                            for m in episode["marks"]])
    ladder = pin(history.focus.ARCHIVE, history.FOCUS_SHA)
    for key, record in history.selector.summarize(ladder["task"])[0].items():
        add("focus_ladder", key, record["marks"])
    for key, episode in data["episodes"].items():
        if episode["identity"] != prior["candidates"][key]:
            raise ValueError("Commissioned candidate identity mismatch")
        marks = []
        for mark in episode["marks"]:
            run = data["executions"][mark["execution_id"]] if mark["execution_id"] else {}
            marks.append(dict(status=mark["status"], trace_sha256=run.get("trace_sha256"),
                              peak_requested_nm=run.get("peak_requested_nm"), peak_stress_pa=run.get("stress_pa")))
        add("locking_collar", key, marks)
    return prior, task_ids, groups


def fold(groups, identities, budgets, held):
    if set(groups) != set(FAMILIES) or held not in FAMILIES:
        raise ValueError("Incorrect family roster")
    development = {k: groups[k] for k in sorted(groups) if k != held}
    scores = {key: {name: history.score(rows.get(key), budgets, FAMILIES[name]) for name, rows in development.items()}
              for key in identities}
    eligible = sorted(key for key, evaluations in scores.items() if all(
        s["status"] == "eligible" for s in evaluations.values()))
    choice = min(eligible, key=lambda k: (identities[k]["mass_kg"], k.split("/")[-1] != "frozen", k), default=None)
    seal = collar.digest([development, identities, budgets, scores, eligible, choice])
    score = history.score(groups[held].get(choice), budgets, FAMILIES[held]) if choice is not None else None
    return dict(development=list(development), decision_sha256=seal, eligible=eligible, choice=choice,
                development_scores=scores, held_out_choice_score=score)


def audit():
    prior, task_ids, groups = records()
    scenarios = {}
    for name, scenario in prior["scenarios"].items():
        budgets = scenario["budgets"]
        folds = {held: fold(groups, prior["candidates"], budgets, held) for held in FAMILIES}
        for held, row in folds.items():
            for key, scores in row["development_scores"].items():
                for family, score in scores.items():
                    if family in history.FAMILIES:
                        old = next(f for f in scenario["folds"].values() if family in f["development_families"])
                        if score != old["development_scores"][key][family]:
                            raise ValueError("Original family score differs")
        scenarios[name] = dict(budgets=budgets, folds=folds)
    return dict(schema="daedalus.five_family_drive_folds.v1", role="retrospective_family_blocked_evaluation",
                sources=[collar.experiment.FOLDS_SHA, DATA_SHA, *prior["sources"]], task_groups=task_ids,
                candidates=prior["candidates"], required_marks=FAMILIES, observations=groups, scenarios=scenarios)


if __name__ == "__main__":
    print(encoded(audit()), end="")
