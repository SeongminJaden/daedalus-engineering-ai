"""Compare per-placement radial corrections with grouped and global magnitudes."""
import json
from collections import defaultdict

import numpy as np

from scripts.workcell_position_disk import (
    ROOT, ENTRY, ERROR_UM, STEP_UM, approach, margin, placements, read,
)

PARENT = "8e0d2dcb9494a2b03bdac84ef73a942050af4be9f01bb82e02defd930ede2de5"


def evaluate(mesh, offset, normals, support, radius, command):
    distance = np.linalg.norm(offset)
    if not 0 <= command * 1e-6 <= distance:
        raise ValueError("Command leaves the radial segment")
    point = offset * (1 - command * 1e-6 / distance)
    limit, direction = margin(point, normals, support, radius)
    contact = approach(mesh, point + direction * ERROR_UM * 1e-6)
    if (contact is None) != (limit > ERROR_UM):
        raise ValueError("Facet and triangle tests disagree")
    return dict(command_um=command, slack_um=limit-ERROR_UM, normal_xz=direction.tolist(), contact_mm=contact)


def study():
    parent = json.loads(read("workcell-position-disk-v1.json", PARENT))
    if (parent["error_um"], parent["step_um"]) != (ERROR_UM, STEP_UM):
        raise ValueError("Positioning assumptions changed")
    entry = json.loads(read("workcell-diagonal-entry-v1.json", ENTRY))
    magnitudes = defaultdict(list)
    for prior in parent["rows"]:
        magnitudes[abs(prior["signed_distance_um"])].append(prior["robust_command_um"])
    single = max(max(group) for group in magnitudes.values())
    rows = []
    for (case, *geometry), prior in zip(placements(entry), parent["rows"], strict=True):
        identity = {k: case[k] for k in ("node", "direction", "signed_distance_um")}
        if any(prior[k] != value for k, value in identity.items()):
            raise ValueError("Placement order changed")
        group = abs(case["signed_distance_um"])
        shared = max(magnitudes[group])
        independent = prior["robust_command_um"]
        row = dict(**identity, magnitude_um=group, independent_um=independent,
                   independent_slack_um=prior["robust_disk_limit_um"] - ERROR_UM,
                   grouped=evaluate(*geometry, shared), single=evaluate(*geometry, single))
        if shared and independent == shared:
            row["preceding"] = evaluate(*geometry, shared - STEP_UM)
            if row["preceding"]["contact_mm"] is None:
                raise ValueError("Expected contact below shared minimum")
        rows.append(row)

    def summarize(subset):
        return dict(count=len(subset), independent_total_um=sum(r["independent_um"] for r in subset),
                    independent_min_slack_um=min(r["independent_slack_um"] for r in subset),
                    **{key: dict(total_um=sum(r[key]["command_um"] for r in subset),
                                 min_slack_um=min(r[key]["slack_um"] for r in subset),
                                 contacts=sum(r[key]["contact_mm"] is not None for r in subset))
                       for key in ("grouped", "single")})

    return dict(schema="daedalus.workcell_shared_command.v1", parent_sha256=PARENT,
                scope="Local synthetic placements. Direction toward the individual bore centre remains known.",
                error_um=ERROR_UM, step_um=STEP_UM, total=summarize(rows),
                groups={str(m): summarize([r for r in rows if r["magnitude_um"] == m]) for m in sorted(magnitudes)},
                rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
