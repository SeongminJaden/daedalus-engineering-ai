"""Register two inspection-riser tool-frame transfers before kinematic qualification."""
import hashlib
import json
import math
from pathlib import Path

from .embodiment_task_family import digest, pose

ROOT = Path(__file__).resolve().parents[2] / "docs/physical_ai"
PROTOCOL = "embodiment-wall-profile-transfer-protocol-v1.json"
PROTOCOL_SHA = "09a66fc73ef4b295256f6cfd206ac2e780b1978ea7327f7f9821853cc7aab8e1"
PRIOR = "embodiment-task-family-v1.json"
LINEAGE = "inspection_riser-v1"
# Synthetic drawing in base-aligned fixture axes. Both sockets use the same riser operation.
DATUM = (375, 125, 25)
START = (-15, -10, -20)
FINISH = (10, 5, 20)
START_ANGLES = (-10, 5, 0)
FINISH_ANGLES = (5, 10, 15)
SOCKETS = ((0, 0, 0), (0, 30, 0))
POSITION_TOL_M = 1e-9
ROTATION_TOL = 1e-10


def load(name, expected):
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f"Source digest mismatch for {name}")
    return json.loads(raw)


def rotation(angles):
    """Entries of Rz @ Ry @ Rx for the registered active extrinsic XYZ convention."""
    x, y, z = map(math.radians, angles)
    cx, cy, cz = map(math.cos, (x, y, z))
    sx, sy, sz = map(math.sin, (x, y, z))
    return (cz*cy, cz*sy*sx-sz*cx, cz*sy*cx+sz*sx,
            sz*cy, sz*sy*sx+cz*cx, sz*sy*cx-cz*sx, -sy, cy*sx, cy*cx)


def same_pose(a, b):
    return (math.dist(a["position_m"], b["position_m"]) <= POSITION_TOL_M and
            max(abs(x-y) for x,y in zip(rotation(a["extrinsic_xyz_deg"]),
                                        rotation(b["extrinsic_xyz_deg"]), strict=True)) <= ROTATION_TOL)


def same_template(a, b, reverse):
    start, end = (b["finish"], b["start"]) if reverse else (b["start"], b["finish"])
    def relative(first, second):
        return [y-x for x,y in zip(first["position_m"], second["position_m"], strict=True)]
    zero = [0., 0., 0.]
    return (same_pose(dict(a["start"], position_m=zero), dict(start, position_m=zero))
            and same_pose(dict(a["finish"], position_m=relative(a["start"], a["finish"])),
                          dict(end, position_m=relative(start, end))))


def audit(new, previous):
    if not new or not previous:
        raise ValueError("Both registered and historical task inventories are required")
    names = {r["task_id"] for r in previous}
    old_lineages = {r["lineage"] for r in previous}
    known = list(previous)
    for r in [*previous, *new]:
        if digest({k:v for k,v in r.items() if k != "task_sha256"}) != r["task_sha256"]:
            raise ValueError("Invalid canonical task digest")
    for r in new:
        if r["task_id"] in names or r["lineage"] in old_lineages or r["split"] != "reserved":
            raise ValueError("Reused task identity or lineage, or wrong split")
        for end in ("start", "finish"):
            if any(same_pose(r[end], s[other]) for s in known for other in ("start", "finish")):
                raise ValueError("Repeated full-pose endpoint")
        if any(same_template(r,s,rev) for s in previous for rev in (False, True)):
            raise ValueError("Historical motion template repeats up to translation or reversal")
        names.add(r["task_id"])
        known.append(r)
    return dict(previous_task_ids=[r["task_id"] for r in previous], previous_lineages=sorted(old_lineages),
                position_distance_tolerance_m=POSITION_TOL_M, rotation_matrix_entry_tolerance=ROTATION_TOL,
                status="passed", checks=["Task ID and lineage against prior manifest",
                "Endpoint position and physical orientation across both manifests and within the new family",
                "Historical endpoint orientation and relative displacement in forward and reverse order"],
                scope="This local audit covers the frozen protocol's full-pose task inventory. "
                      "The two new stations share an explicitly declared fixture template.")


def generate():
    protocol = load(PROTOCOL, PROTOCOL_SHA)
    prior_sha = protocol["source_sha256"][PRIOR]
    old = load(PRIOR, prior_sha)
    if protocol["protocol_sha256"] != digest({k:v for k,v in protocol.items() if k != "protocol_sha256"}):
        raise ValueError("Invalid canonical transfer protocol digest")
    tasks = []
    for n, offset in enumerate(SOCKETS, 1):
        row = dict(task_id=f"inspection_riser-{n:02d}", lineage=LINEAGE, split="reserved",
                   fixture_origin_mm=list(DATUM), station_offset_mm=list(offset),
                   start=pose(DATUM, START, offset, START_ANGLES), finish=pose(DATUM, FINISH, offset, FINISH_ANGLES))
        row["task_sha256"] = digest(row)
        tasks.append(row)
    manifest = dict(schema="daedalus.transfer_fixture.v1", family="inspection_riser", lineage=LINEAGE,
                    split="reserved", frame=protocol["reference_frame"],
                    units=dict(construction_length="mm", position="m", extrinsic_xyz_angles="deg"),
                    construction=dict(datum_base_mm=list(DATUM), station_offsets_mm=list(map(list,SOCKETS)),
                    start_offset_mm=list(START), finish_offset_mm=list(FINISH), start_extrinsic_xyz_deg=list(START_ANGLES),
                    finish_extrinsic_xyz_deg=list(FINISH_ANGLES),
                    rule="Endpoint position = (datum + station offset + endpoint offset)/1000. "
                         "Fixture axes align with base axes. Angles are absolute tool-to-base orientations."),
                    provenance=dict(source="Authored synthetic inspection riser on a 5 mm and 5 degree drawing grid.",
                    generator="projects.manipulator.embodiment_transfer_fixture.generate",
                    permitted_use="Synthetic simulation and evaluation", selection="Both authored stations retained. "
                    "The constants are independent of robot FK, IK, controller predictions and outcomes."),
                    source_sha256={PROTOCOL:PROTOCOL_SHA, PRIOR:prior_sha}, protocol_sha256=protocol["protocol_sha256"],
                    reference=dict(transfer_s=protocol["scoring"]["transfer_s"], hold_s=protocol["scoring"]["hold_s"],
                                   position=old["reference"]["position"], progress=old["reference"]["progress"],
                                   orientation=old["reference"]["orientation"], ik_intervals=old["reference"]["ik_intervals"]),
                    tasks=tasks, duplication_audit=audit(tasks, old["tasks"]),
                    assignment=dict(state="registered_unexecuted", cases_per_task=len(protocol["evaluation_cells_per_target"]),
                                    total_assigned=len(tasks)*len(protocol["evaluation_cells_per_target"]), executed_cases=0,
                                    failure_rule="Retain every assigned station and protocol condition, including failed qualification."))
    manifest["spec_sha256"] = digest(manifest)
    return manifest


if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True, indent=2, allow_nan=False))
