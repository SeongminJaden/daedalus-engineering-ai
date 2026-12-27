"""Verify one local synthetic candidate before a manual WEB or APP review."""
import argparse
import json
from pathlib import Path

from scripts import preflight_app_label_roll_texture as app
from scripts import prepare_label_roll_texture_motion as source


def verify(packet):
    blob = (packet / "label-roll-texture-motion.glb").read_bytes()
    digest = source.sha(blob)
    if digest != source.SOURCE_SHA:
        raise ValueError("Candidate GLB differs from the registered source")
    declared = json.loads((packet / "manifest.json").read_bytes())
    expected = source.manifest()
    if declared != expected:
        raise ValueError("Candidate manifest differs from the regenerated evidence")
    comparison = app.report()
    textured = comparison["textured"]
    if (textured["sha256"] != digest or textured["glb_bytes"] != len(blob)
            or textured["payload"] != expected["hypothetical_app_payload"]):
        raise ValueError("APP preflight describes a different candidate")
    if any(comparison[k] for k in ("host_approval_verified", "device_eligibility_verified", "billing_verified")):
        raise ValueError("Unexpected APP approval claim")
    return dict(schema="daedalus.label_roll_candidate_verification.v1",
                source_sha256=digest, glb_bytes=len(blob),
                indexed_web_jobs=expected["archived_exact_check"]["indexed_jobs"],
                archived_exact_matches=expected["archived_exact_check"]["matching_jobs"],
                archived_scene_matches=expected["archived_scene_check"]["matching_jobs"],
                hypothetical_app_payload_bytes=textured["payload"]["hypothetical_payload_bytes"],
                runtime_vram_measured=False, live_job_list_verified=False,
                host_approval_verified=False, device_eligibility_verified=False,
                billing_verified=False, submission_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.packet), indent=2, allow_nan=False))
