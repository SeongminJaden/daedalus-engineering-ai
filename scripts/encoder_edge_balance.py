"""Separate absent edges from reverse quadrature steps in the continuous event model."""
import hashlib
import json
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/encoder-web-615-exposure.json"
DIGEST = "d73d8d93d4da8d5d70100339eca078a926a955b58ce212c98af7ed68299f2ab0"


def balance(signed, missing):
    # Each surviving interval contributes two edges on each of two channels.
    if len(set(missing)) != len(missing) or any(i not in range(512) for i in missing):
        raise ValueError("Invalid missing periods")
    total = 4 * (512 - len(missing))
    if abs(signed) > total or (total - signed) % 2:
        raise ValueError("Impossible signed event count")
    reverse = (total - signed) // 2
    return dict(forward=total - reverse, reverse=reverse, absent=2048 - total,
                signed=signed, deficit=2048 - signed)


def report():
    raw = ARCHIVE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Changed exposure archive")
    rows = []
    for row in json.loads(raw)["rows"]:
        counts = balance(row["continuous_count"], row["missing_periods"])
        rows.append(dict(scene=row["scene"], rpm=row["rpm"], beam_um=row["beam_um"], **counts))
    return dict(schema="daedalus.encoder_edge_balance.v1", parent_sha256=DIGEST, rows=rows,
                scope="Per revolution, continuous distinct quadrature events with 10 us integration. "
                      "Direction inferred from total and signed events. No clock sampling or physical reversal.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
