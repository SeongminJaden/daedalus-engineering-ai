"""Bound when five consecutive probe hits become available after one packet loss."""
import hashlib
import json
import math
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-cable-dropout.json"
DIGEST = "d9e65704751c0b557f0af484b2a3d3c683e9c3dc761a0155908967f04c728081"


def delivery(size, hits, offset, lost):
    """One-based tick of packet closure. First guaranteed tick has packet offset offset."""
    if size < 1 or hits < 1 or not 0 <= offset < size:
        raise ValueError("Invalid packet schedule")
    run = 0
    for packet in range(1 + 2 * math.ceil(hits / size)):
        if packet == lost:
            run = 0
        else:
            run += size - offset if packet == 0 else size
        if run >= hits:
            return (packet + 1) * size - offset
    raise AssertionError("No delivery within two runs and one partial packet")


def worst_case(size, hits):
    # Loss after the first intact delivery has no effect on the first decision.
    options = []
    for offset in range(size):
        intact = delivery(size, hits, offset, None)
        packets = (intact + offset) // size
        for lost in range(packets):
            options.append(dict(ticks=delivery(size, hits, offset, lost), offset=offset, lost_packet=lost))
    return max(options, key=lambda r: r["ticks"])


def report():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Unexpected dropout archive")
    prior = json.loads(raw)
    jitter = prior["jitter_s"]
    rows = []
    for evidence in prior["rows"]:
        if evidence["status"] != "source_clear":
            continue
        duration = evidence["common_duration_s"]
        for size in (1, 2, 4, 8):
            worst = worst_case(size, prior["hits"])
            rate = math.ceil(worst["ticks"] / (duration - 2*jitter))
            if size == 1 and rate != evidence["sufficient_integer_hz"]["consecutive_after_loss"]:
                raise ValueError("Single-sample baseline changed")
            rows.append(dict(tilt_deg=evidence["tilt_deg"], packet_size=size, worst=worst,
                             sufficient_hz=rate if rate * 2*jitter < 1 else None,
                             margin_at_500hz_ms=1000*(duration - 2*jitter - worst["ticks"]/500)))
    return dict(schema="daedalus.cable_packets.v1", parent_sha256=DIGEST, hits=prior["hits"],
                jitter_s=jitter, rows=rows, scope="WEB 400 cable 2 common contact interval. "
                "One lost packet breaks consecutiveness. Intact packets arrive at their last sample, "
                "without transport delay. Null means no rate under the strict jitter ordering bound.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
