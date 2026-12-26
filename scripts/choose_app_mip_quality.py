"""Select a modeled mip level under explicit memory and image-error limits."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.summarize_app_gpu_samples import number

REPORT = Path("docs/physical_ai/app-mip-quality-control-v1.json")
REPORT_SHA = "d3cba0417926582e505573a4fd6a8f6b01d63be6d05bf0faa71eeb0afab4f995"


def choose(rows, budget_mib, rgb_limit, edge_limit):
    budget, rgb, edge = number(budget_mib, positive=True), number(rgb_limit), number(edge_limit)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Mipmap evidence required")
    scores, seen = [], set()
    for row in rows:
        level = row["first_level"]
        if type(level) is not int or level < 0 or level in seen:
            raise ValueError("Invalid or duplicate mip level")
        seen.add(level)
        memory = number(row["modeled_scene_bytes"])
        error = number(row["mean_absolute_rgb_error"])
        edge_error = number(row["mean_signed_edge_error"])
        failures = [name for name, failed in (("memory", memory > budget*1024**2),
                    ("rgb", error > rgb), ("edge", edge_error > edge)) if failed]
        scores.append(dict(first_level=level, modeled_scene_bytes=memory, rgb_error=error,
                           edge_error=edge_error, failures=failures))
    eligible = [s for s in scores if not s["failures"]]
    selected = min(eligible, key=lambda s:(s["modeled_scene_bytes"], s["rgb_error"], s["first_level"])) if eligible else None
    return dict(budget_mib=budget, rgb_limit=rgb, edge_limit=edge,
                chosen_level=selected["first_level"] if selected else None, scores=scores)


def review(budget_mib, rgb_limit, edge_limit):
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Pinned quality report changed")
    report = json.loads(raw)
    return dict(schema="daedalus.app_mip_quality_choice.v1", report_sha256=REPORT_SHA,
                source_sha256=report["source_sha256"],
                **choose(report["rows"], budget_mib, rgb_limit, edge_limit),
                execution_authorized=False,
                scope="Selection among modeled memory and image-space error observations only. "
                      "APP support, GPU residency and task quality are unverified.")


def audit():
    return dict(schema="daedalus.app_mip_quality_choice_control.v1", synthetic=True,
                cases=[review(b, 1., 1.) for b in (35, 30, 25)])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--budget-mib", type=float)
    p.add_argument("--rgb-limit", type=float)
    p.add_argument("--edge-limit", type=float)
    args = p.parse_args()
    values = (args.budget_mib, args.rgb_limit, args.edge_limit)
    if any(v is not None for v in values) and any(v is None for v in values):
        p.error("Supply all three limits")
    print(json.dumps(review(*values) if values[0] is not None else audit(), indent=2, allow_nan=False))
