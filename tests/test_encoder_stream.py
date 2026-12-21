import json

import numpy as np

from scripts.encoder_stream import COUNTS, ROOT, SLOTS, decode, stream


def test_decoder_keeps_previous_channel_state():
    assert decode(np.array([2, 3, 1, 0]), 0) == (4, 0)
    assert decode(np.array([2, 3, 1, 0]), 1) == (3, 1)
    assert decode(np.array([1, 3, 2, 0]), 0) == (-4, 0)


def test_source_across_phase_wrap():
    arcs = np.arange(SLOTS)[:, None] + np.array([.1, .6])
    row = stream(arcs, [dict(start=0, end=1, count=COUNTS)], [.997, .007])
    assert row["signed_count"] == 2*COUNTS
    assert row["invalid_transitions"] == row["changed_turns"] == 0


def test_stream_matches_archived_partitions():
    archive = json.loads((ROOT/"encoder-web-615-phase.json").read_bytes())
    data = json.loads((ROOT/"encoder-web-615-stream.json").read_bytes())
    assert len(data["rows"]) == 16
    for row in data["rows"]:
        assert row["changed_turns"] == 0
        if row["scene"] == "source":
            assert row["lost_counts"] == row["invalid_transitions"] == 0
            continue
        intervals = next(r["intervals"] for r in archive["rows"]
                         if r["scene"] == row["scene"] and r["exposure_us"] == row["exposure_us"])
        phases = [(row["start"]+k*row["step"])%1 for k in range(data["turns"])]
        assert row["signed_count"] == sum(i["count"] for p in phases for i in intervals
                                          if i["start"] <= p < i["end"])
        assert row["lost_counts"] == 2*row["invalid_transitions"] > 0
