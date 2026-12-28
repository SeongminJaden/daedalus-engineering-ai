"""Controller polling deadline after a latched WEB 400 cable detection."""
import hashlib
import json
import math
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-cable-packets.json"
DIGEST = "11eaf70e04a890809894a13c944516ae131e4c501c0fde0740f1020a226dd537"


def minimum_poll_hz(margin_ms, delay_ms):
    if not math.isfinite(margin_ms) or not math.isfinite(delay_ms) or delay_ms < 0:
        raise ValueError("Invalid time")
    available = margin_ms - delay_ms
    return math.ceil(1000 / available) if available > 0 else None


def report():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Changed packet baseline")
    rows = []
    for case in json.loads(data)["rows"]:
        for delay in (0, 1, 3):
            hz = minimum_poll_hz(case["margin_at_500hz_ms"], delay)
            rows.append(dict(tilt_deg=case["tilt_deg"], packet_size=case["packet_size"],
                             delay_ms=delay, minimum_sufficient_poll_hz=hz,
                             covered_at_500hz=hz is not None and hz <= 500))
    return dict(schema="daedalus.workcell_cable_polling.v1", parent_sha256=DIGEST,
                sample_hz=500, rows=rows, scope="Latched five-hit alarm, one packet loss, "
                "bounded ordered delivery delay and one full asynchronous poll period. "
                "Null means no guarantee from the common interval. No stopping dynamics.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
