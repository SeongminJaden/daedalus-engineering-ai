"""Separate roller and pin surface changes relative to independent WEB 400 deck rays."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_vertical as deck
from scripts import workcell_roller_export as prior

PARENT = "2d7706b48bb857eabb52e55aee98d382c1a2f98c4276d9716e2eb248942941e9"


def separate(roller, pin, datum):
    r, p = roller - datum, pin - datum
    difference = r - p
    index = int(np.argmax(abs(difference)))
    return dict(peak_index=index, signed_peak_mm=float(difference[index]),
                roller_mm=r.tolist(), pin_mm=p.tolist(),
                roller_only=prior.prior.classify(r[None, :], .05).item(),
                pin_only=prior.prior.classify(p[None, :], .05).item())


def study(directory):
    raw = (prior.prior.ROOT / "workcell-roller-export-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed export archive")
    labels, _, source, target, _, observed = prior.scans(directory)
    label = labels["pin-00-0"]
    shifts = (deck.reference(directory / "workcell_glb.low.glb", label["export_sha256"])
              - deck.reference(directory / "workcell.glb", label["source_sha256"]))
    if np.ptp(shifts) > 1e-8:
        raise ValueError("Deck shift varies across references")
    rows = []
    for case in json.loads(raw)["cases"]:
        ref = case["roller_suffix_control"]
        if ref is None:
            continue
        i = case["roller"]
        if [sorted(set(x)) for x in observed[i]] != case["owners"] or ref["reference_count"] != 1:
            raise ValueError("Changed patch ownership")
        pin, = np.flatnonzero(case["valid"][1:]) + 1
        delta = (target[i] - source[i]) * 1000
        result = separate(delta[0], delta[pin], shifts.mean())
        if abs(abs(result["signed_peak_mm"]) - ref["peak_mm"]) > 1e-9:
            raise ValueError("Residual mismatch")
        rows.append(dict(roller=i, pin_end=int(pin - 1), suffix_only=case["available"] is None, **result))
    return dict(schema="daedalus.roller_deck.v1", parent_sha256=PARENT, deck_shift_mm=shifts.tolist(),
                cases=rows, scope="Static WEB 400 depth changes in mm, export minus source, relative "
                "to four bench points. Peak index maximizes absolute roller minus pin difference. "
                "Separate 0.1 mm gates with 0.05 mm datum uncertainty. No mechanical attribution.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
