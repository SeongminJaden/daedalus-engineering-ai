import json
import numpy as np
from projects.manipulator import embodiment_four_hole_timing as study


def test_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_all_requests_and_paired_quintics():
    d=json.loads(study.ARCHIVE.read_bytes())
    old=study.source.radial.previous.pinned(study.plate.ARCHIVE,study.SHA)
    assert set(d["cases"])==set(old["cases"])
    for origin,cases in d["cases"].items():
        assert set(cases)==set(study.plate.sites())
        for site,c in cases.items():
            original=old["cases"][origin][site]
            assert set(c["runs"])==set(original["executions"])
            for key,entry in c["runs"].items():
                base=original["executions"][key]["run"]
                slow=entry["run"]
                assert entry["control_trace_sha256"]==base["trace_sha256"]
                assert entry["gates"]=={k:slow["checks"][k] for k in base["checks"]}
                assert slow["checks"].keys()-entry["gates"].keys()==study.COMMISSIONING_DIAGNOSTICS
                assert all(slow["checks"][k] for k in study.COMMISSIONING_DIAGNOSTICS)
                assert study.source.digest(slow["trace"])==slow["trace_sha256"]
                assert study.prep.baseline.parity.state(slow["trace"][0])==original["start"]
                assert slow["trace"][16]["error_m"]==entry["error_at_old_deadline_m"]
                for a,b in zip(base["trace"][::2],slow["trace"][::3],strict=True):
                    np.testing.assert_allclose(a["reference_q_rad"],b["reference_q_rad"],rtol=0,atol=1e-13)
            for m,row in c["modes"].items():
                if original["modes"][m]["execution_key"] is None:
                    assert row["key"] is None and row["status"]["16"]==row["status"]["24"]


def test_no_incomplete_selection_or_validation_claim():
    assert study.choose({"16":{"passed":7,"failed":1},"24":{"passed":7,"abstained":1}}) is None
    d=json.loads(study.ARCHIVE.read_bytes())
    assert d["spec"]["independent_validation"] is None
    for mode,totals in d["totals"].items():
        assert all(sum(v.values())==8 for v in totals.values())
        assert d["development_ticks"][mode]==study.choose(totals)
