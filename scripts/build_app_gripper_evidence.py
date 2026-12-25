"""Bind gripper aperture and resource measurements for local APP controls."""
import argparse
import json
from pathlib import Path

from scripts.app_gripper_aperture import compare, digest, fixture
from scripts.audit_app_return_resources import profile


def packet(candidate, source=None):
    source = fixture() if source is None else source
    geometry = compare(candidate, source)
    a, b = profile(source), profile(candidate)
    keys = ("bytes", "triangles", "scene_nodes", "hypothetical_payload_bytes")
    return dict(schema="daedalus.app_gripper_evidence.v1",
                source_sha256=digest(source), supplied_sha256=digest(candidate),
                aperture=geometry, resources=dict(source=a, supplied=b,
                    supplied_minus_source={k:b[k]-a[k] for k in keys}),
                service_provenance=None, credit_debit=None,
                scope="Local aperture and hypothetical payload proxies. "
                      "No GPU memory, runtime, service output or billing is measured.")


def controls():
    source = fixture()
    return dict(schema="daedalus.app_gripper_evidence_controls.v1",
                identity=packet(source, source), missing_tooth=packet(fixture(omit_left_tooth=2), source))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(packet(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
