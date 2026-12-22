import json
import pytest
from projects.manipulator import embodiment_arch_drive_duty as duty


def test_nonuniform_clock_and_failure():
    run=dict(commands=[dict(time_s=0,applied_nm=[2]),dict(time_s=.75,applied_nm=[-4])],failure=None,
             clipped_commands=0,sites=[],passes_all=False)
    joint=duty.requirements(run,1,["j"])["joints"][0]
    assert joint["rms_nm"]==pytest.approx(7**.5) and joint["peak_signed_nm"]==-4
    assert joint["peak_hold_s"]==[.75,1]
    with pytest.raises(ValueError):
        duty.requirements(run,.75,["j"])
    run["failure"]={"time_s":.5}
    assert duty.requirements(run,1,["j"])["joints"] is None


def test_exact_archive_and_all_joint_bounds():
    path=duty.refine.prior.previous.adapter.ROOT/"embodiment-arch-drive-duty-v1.json"
    data=json.loads(path.read_text())
    assert duty.study()==data and len(data["cases"])==4
    for c in data["cases"]:
        assert [r["plant_hz"] for r in c["rates"]]==[400,800,1600]
        for r in c["rates"]:
            assert len(r["joints"])==6
            assert all(0<=j["rms_nm"]<=j["peak_abs_nm"]+1e-14 for j in r["joints"])
