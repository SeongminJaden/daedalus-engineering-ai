"""Cross pin and jaw command pitches at a fixed 14 µm position error."""
import json
from itertools import product

from scripts.workcell_jaw_transfer import evaluate, read
from scripts.workcell_jaw_grid import STEP

PARENT = "f1f4333267f31acee9d46db6aa9072b21c87b6c04cb501696988e4796c252bd6"


def study():
    pin = json.loads(read("workcell-web-400-pin-resolution.json", PARENT))
    prior = json.loads(read("workcell-web-400-jaw-transfer.json", pin["parent_sha256"]))
    baseline, = [r for r in prior["rows"] if r["error_um"] == 14]
    rows = []
    for jaw, tip in product((1, 2), repeat=2):
        origins, selected, (row,) = evaluate((14,), jaw, tip)
        if origins != pin["origins_um"] or selected != prior["selected"]:
            raise ValueError("Grid origins or replacement sites changed")
        if jaw == tip == 1 and row != baseline:
            raise ValueError("Original coupled results changed")
        rows.append(dict(jaw_pitch_um=STEP/jaw, pin_pitch_um=STEP/tip, **row))
    return dict(schema="daedalus.coupled_pitch.v1", parent_sha256=PARENT,
                origins_um=origins, selected=selected, rows=rows,
                scope="Synthetic shared XZ origins. Independent 14 µm endpoint errors, "
                "80 µm travel and 1 µm residual source pin clearance.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
