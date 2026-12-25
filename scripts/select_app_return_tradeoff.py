"""Rank source-matched APP return packets under a local payload limit."""
import argparse
import json
import math
from pathlib import Path

from scripts.bind_app_control_completion import (
    boundary_contradicted, registration_contradicted, stress_contradicted, topology_contradicted,
)
from scripts.build_app_return_evidence import STRESS_SOURCES
from scripts.plan_app_input_controls import read_pinned



def texture_rows_consistent(screen):
    """Recompute the registered spatial summary from its finite probe rows."""
    rows = screen.get("rows")
    if not isinstance(rows, list) or len(rows) != 17 * 17:
        return False

    def finite(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)

    maxima = dict(max_height_delta_mm=0., max_uv_error=0., max_rgb_error=0.,
                  max_image_delta=0., max_mapping_delta=0.)
    failures = 0
    for index, row in enumerate(rows):
        if (not isinstance(row, dict) or row.get("source_status") != "measured"
                or row.get("supplied_status") != "measured"):
            return False
        x, y = row.get("x"), row.get("y")
        if (not finite(x) or not finite(y)
                or not math.isclose(x, (index // 17 + .37) / 17, abs_tol=1e-12)
                or not math.isclose(y, (index % 17 + .61) / 17, abs_tol=1e-12)):
            return False
        height, absolute, uv, rgb = (row.get(k) for k in
                                      ("height_delta_mm", "height_abs_error_mm", "uv_error", "max_rgb_error"))
        image, mapping = row.get("image_delta_rgb"), row.get("mapping_delta_rgb")
        if (not all(finite(v) for v in (height, absolute, uv, rgb)) or uv < 0 or rgb < 0
                or not isinstance(image, list) or not isinstance(mapping, list)
                or len(image) != 3 or len(mapping) != 3
                or not all(finite(v) for v in image + mapping)):
            return False
        actual_rgb = max(abs(a + b) for a, b in zip(image, mapping, strict=True))
        if not math.isclose(absolute, abs(height), abs_tol=1e-9) or not math.isclose(rgb, actual_rgb, abs_tol=1e-9):
            return False
        for key, value in (("max_height_delta_mm", absolute), ("max_uv_error", uv),
                           ("max_rgb_error", rgb), ("max_image_delta", max(map(abs, image))),
                           ("max_mapping_delta", max(map(abs, mapping)))):
            maxima[key] = max(maxima[key], value)
        failures += rgb > 2
    if (screen.get("requested_probes") != len(rows) or screen.get("paired_probes") != len(rows)
            or screen.get("probes_above_rgb_tolerance") != failures):
        return False
    return all(finite(screen.get(key)) and math.isclose(screen[key], value, abs_tol=1e-9)
               for key, value in maxima.items())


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
