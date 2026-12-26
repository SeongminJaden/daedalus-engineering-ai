"""Verify the synthetic gripper input and local screens for a future APP trial."""
import hashlib
import json

from scripts.app_gripper_aperture import fixture
from scripts.audit_app_gripper_function import compare
from scripts.audit_app_input_limits import inspect_glb
from scripts.audit_app_return_resources import profile

SOURCE_SHA = "9e4c46ce71e272a919226fbbbc9970d271944c2c329bb3dfd3714f622f489ce8"


def preflight(blob=None):
    source = fixture()
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError("Synthetic gripper source changed")
    blob = source if blob is None else blob
    if blob != source:
        raise ValueError("Expected the pinned synthetic gripper input")
    limits = inspect_glb(blob)
    limits["image_dimensions"] = [list(d) for d in limits["image_dimensions"]]
    if not limits["below_reference_limits"]:
        raise ValueError("Source exceeds desktop reference limits")
    screens = compare(blob, source)
    if screens["review_required"]:
        raise ValueError("Source functional identity check failed")
    return dict(schema="daedalus.app_gripper_preflight.v1", source_sha256=SOURCE_SHA,
                provenance="Procedural Daedalus gripper fixture", limits=limits,
                resource_profile=profile(blob), functional_identity=screens["screens"],
                host_approval_verified=False, cloud_device_verified=False,
                live_quote=None, live_balance_verified=False, submission_authorized=False,
                required_external_checks=["host approval", "eligible cloud workstation",
                                          "billing and credit quote", "explicit cloud authorization"],
                scope="Local source integrity only. Payload is hypothetical; no APP output or GPU measurement.")


if __name__ == "__main__":
    print(json.dumps(preflight(), indent=2, allow_nan=False))
