"""Independent count-reference error budget for the archived WEB 615 joint."""
import hashlib
import json
from pathlib import Path

from scripts import encoder_joint_readout as joint

SOURCE = Path(__file__).resolve().parents[1] / "docs/physical_ai/encoder-web-615-joint-readout.json"
SHA = "dfa3f4847fd3a45153afd01672b4def0cee401b6ed4af9e217bc83b4aa6149b2"


def classify(residual, bound, limit):
    if any(type(n) is not int for n in (residual, bound, limit)) or min(bound, limit) < 0:
        raise ValueError("Expected integer counts and nonnegative bounds")
    if abs(residual) + bound > joint.COUNTS * joint.REDUCTION // 2:
        raise ValueError("Outside monotone displacement domain")
    if abs(residual) + bound <= limit:
        return "within"
    if abs(residual) - bound > limit:
        return "outside"
    return "ambiguous"


def report():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Changed joint archive")
    data = json.loads(raw)
    limit = data["max_missing_on_first_half_turn"]
    rows = []
    for r in data["rows"]:
        n = abs(r["missing"])
        budget = limit - n if r["within_limit"] else n - limit - 1
        rows.append(dict(scene=r["scene"], exposure_us=r["exposure_us"], offset_hz=r["offset_hz"],
                         residual=r["missing"], max_unambiguous_error_counts=budget,
                         decisions={str(e): classify(n, e, limit) for e in (79, 80, 278, 279)}))
    return dict(schema="daedalus.encoder_reference_guard.v1", source_sha256=SHA,
                limit_counts=limit, rows=rows, scope="Archived residuals as hypothetical observations. "
                "Symmetric integer error on an independent reference. Endpoint only, no physical sensor data.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
