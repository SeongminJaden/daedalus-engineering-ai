"""Fill the nominal 28-record cell using the registered short-arm training protocol."""
import argparse
import json
from . import embodiment_sequential_design_choice as choice

paired = choice.paired
source = choice.source
DECISION_SHA = "e431fbb9866c36ae18886df64b288b42e9a7eaba434cb8db91c9e361e9d58a3b"
DECISION_PATH = choice.SHORT_PATH.with_name("embodiment-sequential-design-choice-v1.json")


def study(fit_path):
    prior = paired.bundle.pinned(DECISION_PATH, DECISION_SHA)
    fit = paired.bundle.pinned(fit_path, paired.seq.FIT_SHA)
    train = paired.bundle.pinned(source.gate.data/source.bc.TRAIN, fit["training_file_sha256"])
    arm = source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(), 0.)
    record = next(r for r in fit["rows"] if r["design"] == "nominal")
    model, extra, training = paired.parent.augment(arm, record, train, source.bc.teacher())
    cells = [c for c in prior["cells"] if c["status"] == "evaluated"]
    original = next(c for c in cells if c["design"] == "nominal")
    if (len(training) != 28 or model["parent_model_sha256"] != original["model_sha256"]
        or model["design_sha256"] != original["design_sha256"]
        or source.digest(paired.ROUTES) != prior["routes_sha256"]):
        raise ValueError("Design, training roster or route mismatch")
    paired.check_split(paired.ROUTES, {tuple(r["goal_xyz"]) for r in training})
    model_sha = source.digest(model)

    def issue(request):
        return source.issue(model, request, original["design_sha256"])

    runs = [dict(route=name, **paired.evaluate(arm, goals, issue, model["support"]))
            for name, goals in paired.ROUTES.items()]
    cells.append(dict(design="nominal", method="augmented", model_sha256=model_sha,
                      design_sha256=original["design_sha256"], training_samples=len(training),
                      status="evaluated", **choice.summarize(runs, prior["protocol"])))
    return dict(schema="daedalus.sequential_matched_budget.v1", evaluation_role="reused synthetic routes",
                prior_decision_sha256=DECISION_SHA, fit_sha256=paired.seq.FIT_SHA,
                training_file_sha256=fit["training_file_sha256"], teacher_sha256=fit["teacher_sha256"],
                added_training_records=extra, model=model, model_sha256=model_sha, nominal_augmented_runs=runs,
                routes_sha256=prior["routes_sha256"], seed_q_rad=prior["seed_q_rad"], protocol=prior["protocol"],
                eligible_by_budget={str(n):[c["design"] for c in cells if c["training_samples"]==n and c["eligible"]]
                                    for n in (20,28)}, cells=cells)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fit_report")
    print(json.dumps(study(parser.parse_args().fit_report), sort_keys=True, indent=2, allow_nan=False))
