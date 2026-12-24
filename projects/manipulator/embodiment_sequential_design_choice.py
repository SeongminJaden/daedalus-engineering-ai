"""Compare short and nominal frozen policy-design pairs on two shared sequential routes."""
import argparse
import json

from . import embodiment_sequential_route_holdout as paired

SHORT_SHA = "5ef820d86c16b4f8b809fa055ab1c8fca2f37eae26386169ae6531c67d8a39a2"
SHORT_PATH = paired.bundle.DEFAULT.with_name("embodiment-sequential-route-holdout-v1.json")
source = paired.source


def summarize(routes, protocol):
    if [r["route"] for r in routes] != list(paired.ROUTES):
        raise ValueError("Incomplete route roster")
    results = []
    for route in routes:
        rows = route["rows"]
        if [tuple(r["goal_m"]) for r in rows] != list(paired.ROUTES[route["route"]]):
            raise ValueError("Different waypoint identity")
        for row in rows:
            run, beam = row["run"], row["beam"]
            status = row["status"]
            error = None if run is None else run["terminal_task_error_m"]
            peaks = beam["peaks"] if beam else {}
            stress = (peaks.get("stress_pa") or {}).get("stress_pa")
            displacement = (peaks.get("displacement_m") or {}).get("displacement_m")
            passed = (status == "pass" and run is not None and run["completed"]
                      and error is not None and error <= protocol["goal_limit_m"]
                      and stress is not None and stress <= protocol["stress_limit_pa"]
                      and displacement is not None and displacement <= protocol["displacement_limit_m"])
            results.append(dict(route=route["route"], index=row["index"], goal_m=row["goal_m"],
                                status=status, passed=passed, error_m=error, stress_pa=stress,
                                displacement_m=displacement, clipped_commands=run["clipped_commands"] if run else None,
                                request=row["request"], gate=row["gate"], evidence_sha256=source.digest(row)))
    return dict(rows=results, eligible=all(r["passed"] for r in results))


def study(fit_path):
    old = paired.bundle.pinned(SHORT_PATH, SHORT_SHA)
    fit = paired.bundle.pinned(fit_path, paired.seq.FIT_SHA)
    train = paired.bundle.pinned(source.gate.data/source.bc.TRAIN, fit["training_file_sha256"])
    base_rows = [s for episode in train["episodes"] for s in episode["samples"]]
    cells = []
    for name, offset in (("short", -.02), ("nominal", 0.)):
        rec = next(r for r in fit["rows"] if r["design"] == name)
        arm = source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(), offset)
        design = source.digest(arm.model_dump(mode="json"))
        model = rec["model"]
        if design != model["design_sha256"] or rec["model_sha256"] != source.digest(model):
            raise ValueError("Design or weights mismatch")
        extra = rec["training_records"]
        if (source.digest(extra) != model["demonstrations_sha256"]
            or any(r["split"] != "train" or r["design_sha256"] != design for r in extra)):
            raise ValueError("Training roster mismatch")
        paired.check_split(paired.ROUTES, {tuple(r["goal_xyz"]) for r in base_rows + extra})
        for method in ("original","augmented"):
            cell = dict(design=name, design_sha256=design, method=method)
            if name == "short":
                routes = [case for case in old["cases"] if case["method"] == method]
                sha = rec["model_sha256"] if method == "original" else paired.bundle.MODEL_SHA
                if old["design_sha256"] != design or any(r["model_sha256"] != sha for r in routes):
                    raise ValueError("Short control identity mismatch")
                count = len(base_rows) + len(extra) + (len(paired.parent.TRAIN_POSES) if method == "augmented" else 0)
            elif method == "original":
                def issue(request):
                    return source.issue(model, request, design)
                routes = [dict(route=route, **paired.evaluate(arm, goals, issue, model["support"]))
                          for route, goals in paired.ROUTES.items()]
                sha, count = rec["model_sha256"], len(base_rows) + len(extra)
            else:
                cells.append(dict(**cell, eligible=None, training_samples=None, model_sha256=None,
                                  rows=[], status="no_registered_nominal_augmented_policy"))
                continue
            cells.append(dict(**cell, model_sha256=sha, training_samples=count,
                              status="evaluated", **summarize(routes, old["protocol"])))
    return dict(schema="daedalus.sequential_design_choice.v1", short_report_sha256=SHORT_SHA,
                fit_sha256=paired.seq.FIT_SHA, routes_sha256=old["routes_sha256"], split=old["split"],
                seed_q_rad=old["seed_q_rad"], protocol=old["protocol"], cells=cells,
                eligible_pairs=[[c["design"],c["method"]] for c in cells if c["eligible"]],
                eligible_equal_budget_designs=[c["design"] for c in cells if c["method"]=="original" and c["eligible"]],
                collision_assessed=False, manufacturing_assessed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fit_report")
    print(json.dumps(study(parser.parse_args().fit_report), sort_keys=True, indent=2, allow_nan=False))
