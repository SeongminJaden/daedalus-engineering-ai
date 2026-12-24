"""Measure hollow stock only at recorded achieved knots of the matched-budget policies."""
import json

from . import embodiment_joint_demo_servo_stock as stock
from . import embodiment_sequential_design_choice as choice

BUDGET_SHA = "71c88842121acfaa961a84111c200acb47a166d488f5081e0a9ff5a2b87ba9cf"
BUDGET_PATH = choice.SHORT_PATH.with_name("embodiment-sequential-matched-budget-v1.json")
digest = choice.source.digest


def study():
    matched = choice.paired.bundle.pinned(BUDGET_PATH, BUDGET_SHA)
    short = choice.paired.bundle.pinned(choice.SHORT_PATH, choice.SHORT_SHA)
    kernel = stock.geometry.cad.require_kernel()
    states, occurrences = {}, []
    for name, delta in (("short", -.02), ("nominal", 0.)):
        cell = next(c for c in matched["cells"] if c["design"] == name and c["training_samples"] == 28)
        arm = stock._changed_forearm_length(stock.build_arm(), delta)
        design = digest(arm.model_dump(mode="json"))
        if design != cell["design_sha256"]:
            raise ValueError("Mismatched CAD assembly")
        routes = (matched["nominal_augmented_runs"] if name == "nominal" else
                  [r for r in short["cases"] if r["method"] == "augmented"])
        for route in routes:
            saved = route["rows"]
            if saved[0]["start_q_rad"] != matched["seed_q_rad"]:
                raise ValueError("Unexpected initial state")
            for idx, row in enumerate(saved):
                witness = next(w for w in cell["rows"] if w["route"]==route["route"] and w["index"]==idx)
                if digest(row) != witness["evidence_sha256"]:
                    raise ValueError("Changed waypoint evidence")
                samples = [("terminal", row.get("end_q_rad"))]
                if idx == 0:
                    samples.insert(0, ("start", row["start_q_rad"]))
                for side, q in samples:
                    key = digest([design,q]) if q is not None else None
                    if key is not None and key not in states:
                        if not arm.within_limits(q,tol=0.):
                            raise ValueError("Recorded state outside design limits")
                        states[key] = dict(design_sha256=design,q_rad=q,
                                           pairs=stock.geometry.contacts(arm,q,kernel))
                    occurrences.append(dict(design=name, policy_sha256=cell["model_sha256"],
                                            route=route["route"], waypoint=idx, side=side,
                                            source_status=row["status"], state_id=key,
                                            source_row_sha256=witness["evidence_sha256"],
                                            placement="recorded" if key else (
                                                "blocked" if row["run"] is None else "terminal_q_not_archived")))
    return dict(schema="daedalus.sequential_matched_stock.v1", matched_budget_sha256=BUDGET_SHA,
                short_route_sha256=choice.SHORT_SHA,routes_sha256=matched["routes_sha256"],
                states=states,occurrences=occurrences)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
