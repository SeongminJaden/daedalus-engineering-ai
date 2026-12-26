"""Screen hypothetical memory scenarios for pinned local workcell inputs."""
import argparse
import json

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.preflight_app_complex_workcell import audit


def integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("Invalid " + name)
    return value


def screen(preflight, capacity_bytes, reserved_bytes, fixed_bytes, bytes_per_triangle):
    capacity = integer(capacity_bytes, "capacity", 1)
    reserved = integer(reserved_bytes, "reserve")
    fixed = integer(fixed_bytes, "fixed overhead")
    per_triangle = integer(bytes_per_triangle, "triangle overhead")
    if reserved >= capacity:
        raise ValueError("Reserve must be smaller than capacity")
    if preflight.get("schema") != "daedalus.app_complex_workcell_preflight.v1":
        raise ValueError("Unexpected preflight")
    cases = preflight["cases"]
    if len(cases) != len(PINS) or {c["file"] for c in cases} != set(PINS):
        raise ValueError("Incomplete workcell roster")
    rows = []
    for case in cases:
        if case["sha256"] != PINS[case["file"]]:
            raise ValueError("Changed workcell")
        triangles = integer(case["input_limits"]["triangles"], "triangles", 1)
        payload = integer(case["hypothetical_payload_bytes"], "payload", 1)
        estimated = payload + fixed + triangles * per_triangle
        available = capacity - reserved
        room = available - payload - fixed
        rows.append(dict(file=case["file"], sha256=case["sha256"], triangles=triangles,
                         payload_bytes=payload, modeled_bytes=estimated,
                         margin_bytes=available-estimated,
                         max_bytes_per_triangle=room//triangles if room >= 0 else None,
                         status="within_model" if estimated <= available else "exceeds_model"))
    return dict(schema="daedalus.app_workcell_memory_scenario.v1", capacity_bytes=capacity,
                reserved_bytes=reserved, fixed_bytes=fixed, bytes_per_triangle=per_triangle,
                cases=rows, gpu_fit_verified=False, spending_authorized=False,
                scope="Hypothetical packed payload plus caller-assumed fixed and per-triangle "
                      "overhead. Actual APP allocation, peak VRAM and eligibility are unknown.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("capacity-bytes", "reserved-bytes", "fixed-bytes", "bytes-per-triangle"):
        p.add_argument("--" + name, type=int, required=True)
    args = p.parse_args()
    print(json.dumps(screen(audit(), args.capacity_bytes, args.reserved_bytes,
                            args.fixed_bytes, args.bytes_per_triangle), indent=2))
