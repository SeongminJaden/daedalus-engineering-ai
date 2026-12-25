"""Summarize target ownership precision and recall in joint camera crops."""
import argparse
import json
from pathlib import Path

from scripts.audit_web_joint_visibility import TIMES
from scripts.audit_web_target_raster import VIEWS_USED
from scripts.audit_web_scene_raster import GRID
from scripts.bind_beta_evidence_receipt import sha
from scripts.prepare_complex_workcell_motion import TRACKS


def metrics(rows):
    source = sum(r["source_cells"] for r in rows)
    supplied = sum(r["supplied_cells"] for r in rows)
    retained = sum(r["retained_cells"] for r in rows)
    lost, gained = source-retained, supplied-retained
    union = retained + lost + gained
    return dict(source_cells=source, supplied_cells=supplied, retained_cells=retained,
                lost_cells=lost, gained_cells=gained,
                recall=retained/source if source else None,
                precision=retained/supplied if supplied else None,
                intersection_over_union=retained/union if union else None)


def summarize(report):
    if report.get("schema") != "daedalus.web_joint_visibility.v1" or report.get("status") != "measured":
        raise ValueError("Measured joint visibility report required")
    source, supplied = sha(report.get("source_sha256")), sha(report.get("supplied_sha256"))
    rows = report.get("rows")
    expected = {(t, view, name) for t in TIMES for view in VIEWS_USED for name in TRACKS}
    seen = set()
    if not isinstance(rows, list):
        raise ValueError("Missing camera rows")
    for row in rows:
        key = row["time_s"], row["view"], row["target"]
        if key not in expected or key in seen:
            raise ValueError("Unknown or duplicate camera row")
        seen.add(key)
        a, b, common = (row[k] for k in ("source_cells", "supplied_cells", "retained_cells"))
        if (any(type(v) is not int or v < 0 for v in (a, b, common)) or common > min(a, b)
                or a+b-common > GRID[0]*GRID[1]):
            raise ValueError("Inconsistent ownership counts")
        if source == supplied and (a != b or common != a):
            raise ValueError("Identity ownership mismatch")
    if seen != expected:
        raise ValueError("Incomplete camera rows")
    return dict(schema="daedalus.web_camera_retention.v1", source_sha256=source, supplied_sha256=supplied,
                by_view={v: metrics([r for r in rows if r["view"] == v]) for v in VIEWS_USED},
                by_sample=[dict(time_s=r["time_s"], view=r["view"], target=r["target"],
                                **metrics([r])) for r in rows],
                scope="Counts sum target-crop cells across sampled poses. Crops and times may overlap. "
                      "Precision and recall describe opaque instance ownership, not rendered detection. "
                      "Undefined denominators are null.")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", type=Path, help="Joint visibility report")
    args = p.parse_args()
    print(json.dumps(summarize(json.loads(args.report.read_text())), indent=2, allow_nan=False))
