"""Compare free-running encoder clocks over a fixed physical observation window."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from scripts.encoder_stream import COUNTS, ROOT, SLOTS, decode, scenes

STREAM_SHA = "a805214bf867c07539516b7978cb0b38b9eab6218868318bdea8bbe5b797ae0f"
NOMINAL = 100*SLOTS*128


def observe(visible, frequency, phase=.657, turns=100):
    if not (0 <= phase < 1 and frequency > 0 and turns > 0):
        raise ValueError("Invalid clock or window")
    # Samples k satisfy 0 <= (k + phase) / frequency < turns / 100.
    end = turns*frequency/100
    size = math.ceil(end-phase)
    if size < 1:
        raise ValueError("No samples in window")

    def states(k):
        t = (k+phase)*(100*SLOTS/frequency)
        def channel(x):
            return np.searchsorted(visible.ravel(), (x+.25)%SLOTS-.25, side="right")%2
        return (2*channel(t)+channel(t-.25)).astype(np.int8)

    previous = states(np.array([-1]))[0]
    count = invalid = 0
    for first in range(0, size, 65536):
        block = states(np.arange(first, min(size, first+65536)))
        delta, jumps = decode(block, previous)
        count += delta
        invalid += jumps
        previous = block[-1]
    return dict(frequency_hz=frequency, samples=size,
                last_gap_periods=round(end-(size-1+phase), 9),
                signed_count=count, invalid_transitions=invalid, deficit=turns*COUNTS-count)


def study(export):
    raw = (ROOT/"encoder-web-615-stream.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != STREAM_SHA:
        raise ValueError("Unexpected reference")
    reference = json.loads(raw)["rows"]
    rows = []
    for scene, exposure, visible in scenes(export):
        fixed = next(r for r in reference if r["scene"] == scene and
                     r["exposure_us"] == exposure and r["step"] == 0)
        for offset in (0, -1, 1, -65.536, 65.536):
            result = observe(visible, NOMINAL+offset)
            if not offset and any(result[k] != fixed[k] for k in ("signed_count", "invalid_transitions")):
                raise ValueError("Nominal clock disagrees with stream")
            rows.append(dict(scene=scene, exposure_us=exposure, offset_hz=offset, **result))
    return dict(schema="daedalus.encoder_frequency.v1", parent_sha256=STREAM_SHA, rows=rows,
                scope="Synthetic 6000 rpm, 120 µm beam, initial phase 0.657 sample. Decode over [0,1) s "
                      "from the previous sample with no terminal padding, jitter or index reset.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
