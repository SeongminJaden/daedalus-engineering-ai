"""Plan one synthetic APP stress comparison at a time under a modeled budget."""
import argparse
import hashlib
import json
from pathlib import Path

REPORT = Path("docs/physical_ai/app-stress-residency-v1.json")
REPORT_SHA = "50619522085f78a6f1a9583a7fc718564fe4a2e6c605c0aa838840c60282c41f"
ORDER = ("surface-128-512.glb", "surface-768-512.glb",
         "surface-128-4096.glb", "surface-768-4096.glb")
REQUIRES = ((), (0,), (0,), (1, 2))


def plan(budget_mib, copies, completed=()):
    if type(budget_mib) is not int or budget_mib <= 0 or type(copies) is not int or copies not in (1, 2):
        raise ValueError("Positive integer MiB and one or two copies required")
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Residency evidence digest mismatch")
    rows = {r["name"]: r for r in json.loads(raw)["rows"]}
    done = set(completed)
    known = {r["sha256"] for r in rows.values()}
    if not done <= known:
        raise ValueError("Unknown completion digest")
    eligible_done, steps = set(), []
    for i, name in enumerate(ORDER):
        row = rows[name]
        needed = [ORDER[j] for j in REQUIRES[i] if j not in eligible_done]
        size = copies*row["single_scene_bytes"]
        status = ("unverified_prerequisite" if row["sha256"] in done and needed else
                  "declared_complete" if row["sha256"] in done else
                  "outside_modeled_budget" if size > budget_mib*1024**2 else
                  "awaiting_prerequisites" if needed else "candidate_for_review")
        if row["sha256"] in done and not needed:
            eligible_done.add(i)
        steps.append(dict(file=name, sha256=row["sha256"], modeled_bytes=size,
                          missing_prerequisites=needed, status=status))
    return dict(schema="daedalus.app_residency_plan.v1", budget_mib=budget_mib, copies=copies,
                steps=steps, submission_authorized=False,
                scope="Illustrative packed geometry and RGBA8 mip residency only. "
                      "Completion hashes are declarations, not verified APP receipts. "
                      "Driver, application and scratch memory remain unknown.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--budget-mib", type=int, required=True)
    p.add_argument("--copies", type=int, choices=(1, 2), default=2)
    p.add_argument("--completed-sha256", action="append", default=[])
    args = p.parse_args()
    print(json.dumps(plan(args.budget_mib, args.copies, args.completed_sha256), indent=2))
