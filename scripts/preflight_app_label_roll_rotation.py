"""Local APP input-cost control for the rotating label-roll candidate."""
import json

from scripts.prepare_label_roll_rotation import build, source_build, report
from scripts.preflight_app_label_roll_texture import measure


def audit():
    source, candidate = source_build(), build()
    provenance = report(candidate)
    a, b = measure(source), measure(candidate)
    if (a["payload"] != b["payload"] or a["limits"]["triangles"] != b["limits"]["triangles"]
            or b["sha256"] != provenance["candidate_sha256"]):
        raise ValueError("Changed mesh or texture payload")
    return dict(schema="daedalus.app_label_roll_rotation_preflight.v1",
                source=a, candidate=b, glb_delta_bytes=b["glb_bytes"]-a["glb_bytes"],
                mesh_texture_payload_delta_bytes=0,
                host_approval_verified=False, device_eligibility_verified=False, billing_verified=False,
                app_run=False, spending_authorized=False,
                scope="Local input inspection. Packed mesh/texture payload excludes animation and runtime "
                      "overhead. No GPU memory, cloud cost or APP behavior was measured.")


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,allow_nan=False))
