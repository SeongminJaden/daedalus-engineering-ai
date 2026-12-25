"""Compare a synthetic intact APP control with a smaller-payload boundary defect."""
import json

from scripts.audit_app_boundary_registration import notch_control
from scripts.audit_app_stress_texture import reference
from scripts.build_app_return_evidence import packet
from scripts.select_app_return_tradeoff import select


def audit():
    source = reference("surface-128-512.glb")
    damaged, face = notch_control(source)
    packets = [packet("stress-base", blob, 2, texture_registration=True,
                      surface_topology=True, resource_profile=True) for blob in (source, damaged)]
    intact_payload = packets[0]["resource_profile"]["supplied"]["hypothetical_payload_bytes"]
    damaged_payload = packets[1]["resource_profile"]["supplied"]["hypothetical_payload_bytes"]
    if damaged_payload >= intact_payload:
        raise ValueError("Control no longer has a smaller hypothetical payload")
    return dict(schema="daedalus.app_selection_control.v1", removed_face=face,
                selection=select(packets, intact_payload),
                tight_cap=select(packets, damaged_payload),
                scope="Synthetic boundary defect and hypothetical payload only. No APP output or billing.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
