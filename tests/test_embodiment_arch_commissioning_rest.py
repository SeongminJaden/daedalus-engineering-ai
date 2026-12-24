import hashlib
import json
import numpy as np
from projects.manipulator import embodiment_arch_commissioning_rest as study


def test_source_controls_and_path_identities():
    r=json.loads(study.ARCHIVE.read_bytes())
    for f,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    donor=json.loads(study.wall.parent.ARCHIVE.read_bytes())
    for name,c in r["cases"].items():
        assert c["policy_start_q_rad"]==donor["cases"][name]["rows"][0]["run"]["start"]["q_rad"]
        assert len(c["options"])==6
        for key,opt in c["options"].items():
            if key.endswith("/documented"):
                assert not opt["all_33_parent_pass"] and opt["summary"]["initial_failure"]
                continue
            assert opt["start_rad"]==study.REST[key.split("/")[1]]
            rows=opt["rows"]
            assert len(rows)==17 and rows[0]["q_rad"]==opt["start_rad"] and rows[-1]["q_rad"]==c["policy_start_q_rad"]
            for i,row in enumerate(rows):
                np.testing.assert_array_equal(row["q_rad"],(1-i/16)*np.array(opt["start_rad"])+i/16*np.array(c["policy_start_q_rad"]))
                assert row["pair_count"]==10
            assert opt["summary"]["failed_indices"]==[i for i,row in enumerate(rows) if not all(row["checks"].values())]


def test_selection_requires_every_sample_and_replays_midpoint():
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,c in r["cases"].items():
        valid=sorted((v["mass_kg"],v["joint_distance_rad"],k) for k,v in c["options"].items() if not v["summary"]["failed_indices"])
        assert c["selected"]==(valid[0][2] if valid else None)
        arm=study.wall.parent.bc._changed_forearm_length(study.wall.parent.bc.build_arm(),-.02 if name=="short" else 0.)
        arm=study.wall.section_arm(arm,(40,80,3.5))
        row=c["options"]["40x80x3.5/folded"]["rows"][8]
        pairs=study.wall.physics.schedule.stock_evaluator(arm)(dict(tick=8,q_rad=row["q_rad"]))["pairs"]
        assert study.wall.parent.bc._digest(pairs)==row["stock_sha256"]
    assert study.select({"failed":{"summary":{"sampled_pass":False}}}) is None
