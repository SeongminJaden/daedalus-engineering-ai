import numpy as np
import trimesh

from scripts.screen_workcell_label_roll_axial import closest, clip, screen
from scripts.prepare_workcell_label_roll import fixture, lathe


def test_clipped_triangle_and_axis_crossing():
    tri = np.array([[1.54, .8, -.21], [1.56, .9, -.21], [1.55, .9, -.18]])
    clipped = clip(clip(tri, .85, True), .88, False)
    assert np.all(clipped[:, 1] >= .85) and np.all(clipped[:, 1] <= .88)
    r, y = closest(clipped)
    assert r < .001 and .85 <= y <= .88


def test_ridge_missed_by_midplane_and_open_mesh_withheld():
    parts = fixture()
    shaft = parts["label-roll-arbor"]
    nominal = screen(parts["label-roll-spool"], shaft)
    profile = np.array([(10,845),(57,845),(60,847),(60,850),(53,851),(53,879),
                        (60,880),(60,883),(57,885),(10,885),(10,876),(9.95,875),
                        (10,874),(10,845)])/1000
    ridge = screen(lathe(profile), shaft)
    assert nominal["radial_surface_margin_um"] > 0
    assert ridge["midplane_margin_um"] > 0
    assert ridge["radial_surface_margin_um"] < 0
    broken = parts["label-roll-spool"].copy()
    broken.update_faces(np.arange(len(broken.faces)-1))
    assert screen(broken, shaft)["status"] == "unresolved"
