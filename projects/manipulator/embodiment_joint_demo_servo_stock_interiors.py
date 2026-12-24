"""Place six hollow stock solids at ten joint-linear interiors per achieved-knot interval."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_joint_demo_servo_stock as parent

PARENT_SHA = "c330055c44afb3f1fcc8921d16d31fc07deedfc8062055cb03c88033d4c28631"
N = 10


def read_parent(path=None):
    if path is None:
        raw = (json.dumps(parent.audit(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    else:
        raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT_SHA:
        raise ValueError("Source knot audit SHA-256 mismatch")
    return json.loads(raw)


def study(path=None):
    source = read_parent(path)
    kernel = parent.geometry.cad.require_kernel()
    result = dict(schema="daedalus.joint_demo_servo_stock_interiors.v1",
                  parent_sha256=PARENT_SHA, servo_sha256=source["report_sha256"],
                  lineage=source["lineage"], interior_count_per_interval=N, cases=[])
    changes = {"short": -.02, "nominal": 0., "long": .02}
    for case in source["cases"]:
        arm = parent._changed_forearm_length(parent.build_arm(), changes[case["design"]])
        design = parent._digest(arm.model_dump(mode="json"))
        if design != case["design_sha256"]:
            raise ValueError("CAD design identity mismatch")
        knots = case["rows"]
        interiors = []
        for left, right in zip(knots, knots[1:]):
            start, end = left["achieved_q_rad"], right["achieved_q_rad"]
            if start is None or end is None:
                continue
            for index in range(1, N + 1):
                f = index / (N + 1)
                q = [a + f*(b-a) for a, b in zip(start, end, strict=True)]
                if not arm.within_limits(q, tol=0.):
                    raise ValueError("Interpolated position outside joint travel")
                pair = parent._digest([left["pair_id"], right["pair_id"], index, N+1])
                same = start == end
                pairs = left["stock_pairs"] if same else parent.geometry.contacts(arm, q, kernel)
                interiors.append(dict(pair_id=pair, row_id=parent._digest([pair, design]),
                    left_row_id=left["row_id"], right_row_id=right["row_id"],
                    index=index, denominator=N+1, interpolated_q_rad=q,
                    interpolated_time_s=left["time_s"] + f*(right["time_s"]-left["time_s"]),
                    reused_stationary_knot=same, stock_pairs=pairs))
        result["cases"].append(dict(design=case["design"], design_sha256=design,
                                    source_knots=knots, interiors=interiors))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--knot-report", type=Path, help="Existing byte-pinned parent CAD JSON")
    args = parser.parse_args()
    print(json.dumps(study(args.knot_report), sort_keys=True, indent=2, allow_nan=False))
