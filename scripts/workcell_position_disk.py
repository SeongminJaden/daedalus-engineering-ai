"""Test worst-case lateral errors after quantised pin alignment."""
import json
import math

import numpy as np

from scripts.workcell_diagonal_correction import (
    ROOT, ENTRY, STEP_UM, approach, placements, radial_limit, read,
)

PARENT = "15f0b3a1bb738457eaad64b7e49f608a15b6d987557ff38410ac2045ac7dbb09"
ERROR_UM = 1.


def margin(offset, normals, support, radius):
    slack = support - radius - normals @ offset
    i = int(np.argmin(slack))
    return float(slack[i]*1e6), normals[i]


def study():
    parent = json.loads(read("workcell-diagonal-correction-v1.json", PARENT))
    entry = json.loads(read("workcell-diagonal-entry-v1.json", ENTRY))
    rows = []
    for (case, mesh, offset, normals, support, radius), prior in zip(
            placements(entry), parent["rows"], strict=True):
        identity = {k: case[k] for k in ("node", "direction", "signed_distance_um")}
        if any(prior[k] != v for k, v in identity.items()):
            raise ValueError("Placement order changed")
        unit = offset / np.linalg.norm(offset)
        command = prior["first_clear_um"]
        current = offset - unit * command * 1e-6
        disk, witness = margin(current, normals, support, radius)
        if disk <= 0:
            raise ValueError("Expected a clear starting command")
        delta = min(.001, disk / 2)
        inside = approach(mesh, current + witness * (disk - delta) * 1e-6)
        outside = approach(mesh, current + witness * (disk + delta) * 1e-6)
        if inside is not None or outside is None:
            raise ValueError("Facet limit disagrees with triangle sweep")

        def check(move):
            at = offset - unit * move * 1e-6
            allowance, normal = margin(at, normals, support, radius)
            hit = approach(mesh, at + normal * ERROR_UM * 1e-6)
            if (hit is None) != (allowance > ERROR_UM):
                raise ValueError("Error disk witness disagrees with margin")
            return allowance, hit

        limit = radial_limit(offset, normals, support, radius + ERROR_UM*1e-6)
        robust = (math.floor(limit*1e6 / STEP_UM) + 1) * STEP_UM if disk <= ERROR_UM else command
        new_disk, hit = check(robust)
        previous = check(robust - STEP_UM)[1] if robust else None
        if hit is not None or (robust and previous is None):
            raise ValueError("Expected the first robust command")
        rows.append(dict(**identity, command_um=command, disk_limit_um=disk, normal_xz=witness.tolist(),
                         witness_delta_um=delta, outside_contact_mm=outside, robust_command_um=robust,
                         robust_disk_limit_um=new_disk, previous_worst_contact_mm=previous))
    return dict(schema="daedalus.workcell_position_disk.v1", parent_sha256=PARENT, error_um=ERROR_UM,
                step_um=STEP_UM, rows=rows, scope="Synthetic lateral disk. Strict clearance excludes tangency.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
