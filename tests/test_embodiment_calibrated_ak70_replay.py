from copy import deepcopy
import pytest
from projects.manipulator import embodiment_calibrated_ak70_replay as study


def test_only_admissible_source_rows():
    doc=study.study.enc.io.pinned(study.SOURCE)
    for c in doc["cases"].values():
        assert {key for key,row in c["rows"].items() if study.admissible(row)}=={"adapted_radial"}
        changed=deepcopy(c["rows"]["adapted_radial"])
        changed["endpoint"]["checks"].pop("position")
        assert not study.admissible(changed)


def test_static_failure_does_not_run(monkeypatch):
    io=study.study.enc.io
    pinned=io.pinned
    def invalid(ref):
        doc=pinned(ref)
        if ref==study.SOURCE:
            doc["cases"]["ak70"]["rows"]["adapted_radial"]["endpoint"]["checks"]["stress"]=False
        return doc
    def forbidden(*args,**kwargs):
        pytest.fail("Static failure reached plant")
    monkeypatch.setattr(io,"pinned",invalid)
    monkeypatch.setattr(study.study.enc.route.drain.loaded.timed.prior.mass_plant,"movement",forbidden)
    r=study.report()
    assert r["status"]=="withheld_static" and r["run"] is r["trial"] is None
