import json
import numpy as np
import pytest
from projects.manipulator.embodiment_fixture_feedforward import ROOT, commands


def test_signed_correction_preserves_source_target_and_orientation():
    target=dict(index=0,position_base_m=[2.,3.,4.],rotation_base=np.eye(3).tolist())
    gravity=dict(index=0,solved=True,linear_tool_displacement_base_m=[.25,-.5,0.])
    corrected,=commands([target],[gravity])
    assert corrected["position_base_m"]==[1.75,3.5,4.]
    assert target["position_base_m"]==[2.,3.,4.]
    assert target["rotation_base"]==corrected["rotation_base"]
    with pytest.raises(ValueError):
        commands([target],[dict(gravity,index=1)])


def test_paired_knot_and_interpolation_results():
    report=json.loads((ROOT/"embodiment-fixture-feedforward-v1.json").read_bytes())
    assert len(report["cases"])==8
    for cell in report["cases"]:
        assert cell["kinematics"]["status"]=="pass"
        assert cell["previous_passing_knots"]==0 and cell["passing_knots"]==13
        assert cell["sampled_peak"]["error_m"]>report["position_limit_m"]
        for knot in cell["knots"]:
            assert len(knot["sides"])==(1 if knot["index"] in (0,12) else 2)
            for side in knot["sides"]:
                assert np.linalg.norm(side["loaded_residual_base_m"])==pytest.approx(side["error_m"])
                assert side["error_m"]<=report["position_limit_m"]<side["previous_error_m"]
