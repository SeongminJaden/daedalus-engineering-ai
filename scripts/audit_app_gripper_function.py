"""Combine local gripper functional screens with source-matched resource proxies."""
import argparse
import json
from pathlib import Path

from scripts import app_gripper_aperture as aperture
from scripts import audit_app_gripper_faces as faces
from scripts import qualify_beta_controls as qualification


def compare(candidate, source=None):
    source = aperture.fixture() if source is None else source
    report = dict(schema="daedalus.app_gripper_function.v1",
                  source_sha256=aperture.digest(source), supplied_sha256=aperture.digest(candidate))
    geometry = qualification.app_qualification(candidate, source)
    normals = faces.compare(candidate, source)
    if (geometry["source_sha256"], geometry["supplied_sha256"]) != (
            normals["source_sha256"], normals["supplied_sha256"]):
        raise ValueError("Mismatched functional screen assets")
    statuses = {key: geometry[key] for key in ("aperture", "height")}
    rows = normals.get("rows", [])
    statuses["faces"] = ("unresolved" if normals["status"] != "measured" or not rows
                         or any(r["status"] == "unresolved" for r in rows) else
                         "outside_screen" if any(r["status"] == "outside_screen" for r in rows)
                         else "within_screen")
    report.update(screens=statuses, resource_delta=geometry.get("resource_delta"),
                  review_required=any(s != "within_screen" for s in statuses.values()),
                  scope="Local sampled geometry and hypothetical payload only. "
                        "No grasp stability, APP output, GPU usage or service provenance is established.")
    return report


def controls():
    source = aperture.fixture()
    variants = dict(identity=source, reversed_left=faces.reversed_left(source),
                    lifted_jaw=qualification.engagement.lifted_jaw(source),
                    missing_tooth=aperture.fixture(omit_left_tooth=2))
    return dict(schema="daedalus.app_gripper_function_controls.v1",
                cases={name: compare(blob, source) for name, blob in variants.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
