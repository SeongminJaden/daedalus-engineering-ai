import json
from projects.manipulator import embodiment_keyed_plate_codesign as study


def test_byte_archive():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_selection_uses_development_only():
    d=json.loads(study.ARCHIVE.read_bytes())
    picks={k:study.choose(d["development"],b) for k,b in study.SPEC["budgets"].items()}
    assert picks==d["picks"]
    assert d["seal_sha256"]==study.source.digest([study.SHA,study.SPEC,picks,study.source.digest(d["development"])])
    assert len(d["development"])==4 and set(d["evaluation"])==set(picks.values())-{None}
    assert study.choose(d["development"],[0.,4.,1.5]) is None


def test_task_separation_clock_and_actual_handoff():
    d=json.loads(study.ARCHIVE.read_bytes())
    prior=study.source.radial.previous.pinned(study.panel.ARCHIVE,study.SHA)
    for name,cases in (("development",d["development"]),("evaluation",d["evaluation"])):
        for key,c in cases.items():
            part=c["part"]
            old=prior["cases"][part]["families"]["clip_seat"]["legs"]
            first,second=c["legs"]
            goals=[first["goal_m"],second["goal_m"]]
            assert goals==(study.panel.FAMILIES["clip_seat"] if name=="development" else study.SPEC["goals_m"])
            if name=="development" and c["ticks"]==16:
                assert first["run"]==old[0]["outcome"]["run"] and second["run"]==old[1]["outcome"]["run"]
                continue
            assert first["start"]==old[0]["start"]
            if first["status"]=="passed":
                assert second["start"]==study.prep.baseline.parity.state(first["run"]["trace"][-1])
            else:
                assert second["run"] is None and second["status"]=="blocked"
            for leg in c["legs"]:
                if leg["run"]:
                    run=leg["run"]
                    assert run["ticks"]==c["ticks"] and study.source.digest(run["trace"])==run["trace_sha256"]
