"""Rank source-matched APP return packets under a local payload limit."""
import argparse
import json
from pathlib import Path

from scripts.bind_app_control_completion import (
    boundary_contradicted, registration_contradicted, stress_contradicted, topology_contradicted,
)
from scripts.build_app_return_evidence import STRESS_SOURCES
from scripts.plan_app_input_controls import read_pinned
from scripts.validate_app_spatial_rows import texture_rows_consistent




def select(packets, payload_limit_bytes):
    if type(payload_limit_bytes) is not int or payload_limit_bytes <= 0:
        raise ValueError("Expected positive integer payload limit")
    if not 1 <= len(packets) <= 8:
        raise ValueError("Expected one to eight return packets")
    cases = {row["file"]: row for row in read_pinned("app-input-limits-v1.json")["cases"]}
    source_hash = case_id = None
    rows = {}
    for packet in packets:
        if not isinstance(packet, dict) or packet.get("schema") != "daedalus.app_return_evidence.v1":
            raise ValueError("Invalid APP packet")
        case = packet.get("case_id")
        if case not in STRESS_SOURCES:
            raise ValueError("Expected a stress case")
        expected = cases[STRESS_SOURCES[case]]["sha256"]
        output = packet.get("supplied_sha256")
        if (not isinstance(output, str) or len(output) != 64
                or any(c not in "0123456789abcdef" for c in output) or output in rows):
            raise ValueError("Invalid or duplicate output hash")
        if source_hash is not None and (source_hash != expected or case_id != case):
            raise ValueError("Returns must share the same source case")
        source_hash, case_id = expected, case
        fields = ("measurement", "texture_registration", "surface_topology",
                  "boundary_registration", "resource_profile")
        for field in fields:
            value = packet.get(field)
            if (not isinstance(value, dict) or value.get("source_sha256") != expected
                    or value.get("supplied_sha256") != output):
                raise ValueError("Missing or mismatched " + field)
        m, texture, topology, boundary, resource = (packet[field] for field in fields)
        expected_schema = ("daedalus.app_texture_minification_return.v1" if case == "stress-texture"
                           else "daedalus.app_stress_control.v1")
        if (m.get("schema") != expected_schema or texture.get("schema") != "daedalus.app_spatial_texture.v1"
                or resource.get("schema") != "daedalus.app_return_resources.v1"):
            raise ValueError("Unexpected measurement schema")
        # Comparable returns must use the registered quality limits. A packet
        # generated with a permissive tolerance can otherwise appear to pass.
        texture_measure = m if case == "stress-texture" else m.get("texture")
        if (type(packet.get("tolerance")) is not int or packet["tolerance"] != 2
                or packet.get("tolerance_unit") != "encoded_rgb_levels"
                or not isinstance(texture_measure, dict)
                or texture_measure.get("tolerance_rgb_levels") != 2
                or texture.get("tolerance_rgb_levels") != 2
                or texture.get("height_tolerance_mm") != 0.1
                or (case != "stress-texture" and
                    (not isinstance(m.get("geometry_screen"), dict)
                     or m["geometry_screen"].get("tolerance_mm") != 0.1))):
            raise ValueError("Return quality limits differ from registered limits")
        supplied = resource.get("supplied")
        if not isinstance(supplied, dict):
            raise ValueError("Invalid resource profile")
        payload = supplied.get("hypothetical_payload_bytes")
        if (resource.get("status") != "measured" or type(payload) is not int or payload <= 0
                or supplied.get("bytes") != packet.get("supplied_bytes")):
            raise ValueError("Invalid resource profile")
        failures = []
        for name, failed in (("stress", stress_contradicted(m)),
                             ("texture", registration_contradicted(texture) or not texture_rows_consistent(texture)),
                             ("topology", topology_contradicted(topology)),
                             ("boundary", boundary_contradicted(boundary)),
                             ("payload", payload > payload_limit_bytes)):
            if failed:
                failures.append(name)
        rows[output] = dict(payload_bytes=payload, failed_screens=failures,
                            status="ineligible" if failures else "eligible")
    eligible = [key for key, row in rows.items() if row["status"] == "eligible"]
    selected = min(eligible, key=lambda key: (rows[key]["payload_bytes"], key), default=None)
    return dict(schema="daedalus.app_return_tradeoff.v1", source_sha256=source_hash, case_id=case_id,
                payload_limit_bytes=payload_limit_bytes, rows=rows, selected_sha256=selected,
                scope="Local screen of source-matched returns. Selection uses hypothetical payload "
                      "only. No receipt authentication, service quality, GPU memory or spending approval.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload-limit-bytes", type=int, required=True)
    parser.add_argument("packets", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps(select([json.loads(p.read_text()) for p in args.packets], args.payload_limit_bytes),
                     indent=2, allow_nan=False))
