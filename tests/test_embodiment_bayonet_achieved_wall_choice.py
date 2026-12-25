import json
from projects.manipulator import embodiment_bayonet_achieved_wall_choice as study


def test_byte_reproduction():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_all_four_trace_identities_and_gates():
    d=json.loads(study.ARCHIVE.read_bytes())
    thin,thick=d["designs"]["3.5"],d["designs"]["4.0"]
    assert thin["state_sha256"]!=thick["state_sha256"]
    records=[r for design in d["designs"].values() for r in design["cases"].values()]
    assert len({r["trace_sha256"] for r in records})==4
    run=d["new_thin_nominal"]["run"]
    row=thin["cases"]["nominal"]
    assert row["trace_sha256"]==study.source.digest(run["trace"])
    protocol=study.contact.timegrid.parent.touch.parent
    controls=study.source.radial.previous.pinned(protocol.control.ARCHIVE,protocol.CONTROL_SHA)
    assert row["raw_force_pass"]==all(abs(s["force_n"]-.75)<=controls["tracking_tolerance_n"] for s in run["trace"][-51:])
    for r in records:
        assert r["physical"]["stress"]==(r["peak_stress_pa"]<=d["limits"]["stress_limit_pa"])
        assert r["raw_eligible"]==(r["raw_force_pass"] and all(r["physical"].values()))
    for k,v in study.REQUIREMENTS.items():
        assert study.choose(d["designs"],v)==d["decisions"][k]


def test_missing_requested_mode_and_failed_constraint():
    designs={"A":dict(forearm_mass_kg=.3,cases={}),"B":dict(forearm_mass_kg=.4,cases={"nominal":{"raw_eligible":True}})}
    req=study.REQUIREMENTS["nominal_only"]
    assert study.choose(designs,req)==dict(statuses={"A":"unassessed","B":"passed"},selected="B")
    designs["B"]["cases"]["nominal"]["raw_eligible"]=False
    assert study.choose(designs,req)["selected"] is None
