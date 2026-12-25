import json
import numpy as np
import pytest
from projects.manipulator import embodiment_radial_vertical_wall_response as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_mass_geometry_and_fixed_trace():
    d=read()
    first,second=d["baseline"],d["candidate"]
    for row,t in ((first,.0035),(second,.004)):
        beam=row["properties"]["beam"]
        area=.04*.08-(.04-2*t)*(.08-2*t)
        assert beam["mass_kg"]==pytest.approx(area*beam["length_m"]*2700)
        assert row["stock_pair_count"]==490
    assert first["properties"]["design_sha256"]!=second["properties"]["design_sha256"]
    src=study.paths.radial.previous.pinned(study.source.ARCHIVE,study.PARENT)
    assert d["sampled_trace_sha256"]==study.source.timing.digest(src["fine"]["trace"])
    for sample in second["samples"]:
        idx=sample["tick"]-(sample["side"]=="left")
        assert sample["applied_nm"]==src["fine"]["trace"][idx]["command"]["applied_nm"]
    assert d["candidate_tracking"] is None and d["candidate_closed_loop_torque"] is None


def test_peak_wrench_and_torque_consistency():
    d=read()
    src=study.paths.radial.previous.pinned(study.source.ARCHIVE,study.PARENT)
    witness=d["candidate"]["peaks"]["stress_pa"]
    q,v=(np.array(src["fine"]["trace"][witness["tick"]][k]) for k in ("q_rad","qd_rad_s"))
    arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,4))
    actual=study.source.loaded.payload.torque(arm,q,v,np.array(witness["instantaneous_qdd_rad_s2"]),d["payload_kg"])
    assert actual==pytest.approx(witness["applied_nm"],abs=1e-9)
    assert d["candidate"]["checks"]["stress"]==(witness["stress_pa"]<=100000.)
    assert d["baseline"]["checks"]["stress"] is False


def test_byte_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
