import hashlib
import json

import numpy as np
import pytest
from projects.manipulator import embodiment_arch_preparation_sections as study


def test_sources_envelope_and_frontier():
    result=json.loads(study.ARCHIVE.read_bytes())
    for name,digest in result["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==digest
    assert study.within_envelope((60,80,3.5)) and not study.within_envelope((60,80.01,3.5))
    for case in result["cases"].values():
        records=case["candidates"]
        assert records["35x85x3.5"]["rows"] is None and records["35x85x3.5"]["objectives"] is None
        vectors={k:np.array(r["objectives"]) for k,r in records.items() if r["status"]=="assessed"}
        expected={k for k,v in vectors.items() if not any(np.all(w<=v) and np.any(w<v) for w in vectors.values())}
        assert set(case["demand_frontier"])==expected
        assert all(not r["eligible"] for r in records.values()) and not case["eligible_frontier"]


def test_equal_area_state_identity_and_midpoint_replay():
    result=json.loads(study.ARCHIVE.read_bytes())
    source=json.loads(study.wall.straight.ARCHIVE.read_bytes())
    for name,case in result["cases"].items():
        records=case["candidates"]
        a,b=records["40x80x3.5"],records["60x60x3.5"]
        assert a["objectives"][0]==pytest.approx(b["objectives"][0])
        old=study.wall.parent.bc._changed_forearm_length(study.wall.parent.bc.build_arm(),-.02 if name=="short" else 0.)
        for trial in (a,b):
            assert [r["q_rad"] for r in trial["rows"]]==[r["q_rad"] for r in source["cases"][name]["rows"]]
            arm=study.wall.section_arm(old,trial["dimensions_mm"])
            assert study.wall.properties(arm)==trial["properties"]
            assert len(trial["rows"])==33 and all(r["pair_count"]==10 for r in trial["rows"])
            row=trial["rows"][16]
            pairs=study.wall.physics.schedule.stock_evaluator(arm)(dict(tick=16,q_rad=row["q_rad"]))["pairs"]
            assert study.wall.parent.bc._digest(pairs)==row["stock_sha256"]
            assert row["min_gap_mm"]==min(p["distance_mm"] for p in pairs)
