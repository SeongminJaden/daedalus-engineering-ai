import numpy as np

from scripts import tag_turn_reflection_control as control


def test_reflected_asymmetric_and_symmetric_rows():
    rgb = np.array([[[0, 0, 0], [1, 0, 0], [1, 0, 0]], [[2, 0, 0]]*3])
    assert control.compare(rgb, True, False)["changed"] == 2
    assert control.compare(rgb, False, True)["fraction"] == 1/3
    assert control.compare(rgb, True, True)["changed"] == 0


def test_workcell_texel_grid():
    report = control.report()
    assert report["texels"] == 25600
    assert [c["changed"] for c in report["cases"]] == [0, 4096, 4096, 0]
