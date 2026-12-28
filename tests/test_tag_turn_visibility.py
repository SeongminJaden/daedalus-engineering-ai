import numpy as np

from scripts import tag_turn_visibility as study


def test_depth_and_off_axis_blockers():
    eye = np.zeros(3)
    points = np.array([[0.,0.,1.],[2.,0.,1.]])
    triangle = np.array([[[-.2,-.2,.5],[.2,-.2,.5],[0,.2,.5]]])
    assert study.blocked(eye,points,triangle).tolist() == [True,False]
    assert study.blocked(eye,points,triangle[:,::-1]*2).tolist() == [True,False]
    assert not study.blocked(eye,points,triangle*3).any()
    assert not study.blocked(eye,points,triangle-1).any()


def test_source_probes_clear():
    data = study.report()
    assert data["other_triangles"] == 499144
    assert data["clear_of_36"] == [36]*9
    assert not data["blocked_by"]
