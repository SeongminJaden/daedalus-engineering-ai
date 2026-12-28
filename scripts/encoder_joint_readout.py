"""Map archived free-running quadrature readings to a hypothetical geared joint."""
import hashlib
import json
import math
from pathlib import Path

PARENT = "4f33977e2a1e49cd1a6d869b353cb801263e371533e3eed687faff234252b79b"
ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/encoder-web-615-frequency.json"
COUNTS = 2048
REDUCTION = 100
RADIUS_MM = 200
LIMIT_MM = .5


def displacement(missing):
    angle = math.tau * missing / (COUNTS * REDUCTION)
    return 2 * RADIUS_MM * abs(math.sin(angle / 2))


def report():
    raw = ARCHIVE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PARENT:
        raise ValueError("Unexpected frequency archive")
    rows = []
    for row in json.loads(raw)["rows"]:
        missing = 100 * COUNTS - row["signed_count"]
        if missing != row["deficit"]:
            raise ValueError("Inconsistent motor count")
        error = displacement(missing)
        rows.append(dict(scene=row["scene"], exposure_us=row["exposure_us"],
                         offset_hz=row["offset_hz"], missing=missing,
                         output_lag_deg=360 * missing / (COUNTS * REDUCTION),
                         tip_error_mm=error, within_limit=error <= LIMIT_MM))
    limit = math.floor(math.asin(LIMIT_MM / (2 * RADIUS_MM)) * COUNTS * REDUCTION / math.pi)
    return dict(schema="daedalus.encoder_joint_readout.v1", parent_sha256=PARENT,
                reduction=REDUCTION, radius_mm=RADIUS_MM, limit_mm=LIMIT_MM,
                max_missing_on_first_half_turn=limit, rows=rows,
                scope="Ideal motor-side encoder, one second at 6000 rpm, 100:1 reduction, no reset. "
                      "End-of-window position estimate only. No physical tip motion or feedback simulation.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
