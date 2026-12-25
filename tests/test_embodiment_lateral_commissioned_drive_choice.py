import pytest
from projects.manipulator import embodiment_lateral_commissioned_drive_choice as study


@pytest.fixture(scope="module")
def result():
    return study.audit()


def test_matched_release_and_independent_peak(result):
    episode = result["candidate"]
    digest = study.source.digest
    control = study.source.radial.previous.pinned(study.source.ARCHIVE.with_name(study.PARENT),study.SHA)
    for phase in ("movement","hold"):
        assert episode[phase]["source_reference_sha256"] == control[phase]["source_reference_sha256"]
    assert all(episode["hold"]["trace"][-1][k]==episode["task"]["run"]["trace"][0][k] for k in study.commission.STATE)
    donor = study.source.radial.bc.build_arm()
    j, = [i for i,a in enumerate(donor.actuated_joints()) if a.name=="j2_shoulder"]
    for part,e in ((study.AK10,episode),(study.AK80,control)):
        phases = [e["movement"],e["hold"],e["task"]["run"]]
        assert all(digest(p["trace"])==p["trace_sha256"] for p in phases)
        peak = max(abs(t["command"]["requested_nm"][j]) for p in phases for t in p["trace"] if t["command"])
        assert result["rows"][part]["peak_shoulder_nm"]==peak
        assert result["rows"][part]["task_error_m"] == e["task"]["run"]["terminal_error_m"]


def test_missing_and_failed_excluded(result):
    ep = result["candidate"]
    part = study.transfer.prior.sizing.references()[study.AK10]
    unknown = study.summarize(ep,dict(part,nominal_speed_rad_s=None),.31,1,None)
    assert unknown["status"]=="unknown" and unknown["checks"]["speed"] is None
    failed = study.summarize(dict(ep,released=False,hold=None,task=dict(status="blocked_commissioning",run=None)),part,.31,1,1.30)
    assert failed["status"]=="ineligible" and failed["task_error_m"] is None and len(failed["phase_trace_sha256"])==1
    assert not study.frontier({"a":unknown,"b":failed})


def test_frontier_preserves_tradeoffs_and_ties():
    def row(m,t,e):
        return dict(status="eligible",combined_mass_kg=m,peak_shoulder_nm=t,task_error_m=e)
    options = dict(a=row(1,2,3),b=row(1,2,3),c=row(3,3,3),d=row(3,1,3))
    assert study.frontier(options)==["a","b","d"]


def test_regeneration_matches_canonical_archive(result):
    import hashlib
    import json

    archive = study.source.ARCHIVE.with_name("embodiment-lateral-commissioned-drive-choice-v1.json")
    payload = (json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()
    assert hashlib.sha256(payload).hexdigest()=="a9cdb22a6e8b926ef26cf6438367ab399d3122d788086737b7cd4c1c2d8d4ab4"
    assert archive.read_bytes()==payload
