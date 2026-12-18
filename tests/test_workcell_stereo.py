import json
import numpy as np

from scripts.workcell_stereo import PLANE, ROOT, X, Z, scene, visible


def test_perspective_and_depth_cutoff():
    camera=[0., PLANE+1.,0.]
    tri=np.array([[[-.1,PLANE+.5,-.1],[.1,PLANE+.5,-.1],[0,PLANE+.5,.1]]])
    x,z=np.array([-.16,.16,.22]),np.array([-.15])
    assert visible(tri,camera,x,z).ravel().tolist()==[False,False,True]
    assert visible(tri[:,::-1],camera,x,z).ravel().tolist()==[False,False,True]
    assert visible(tri-[0,.6,0],camera,x,z).all()


def test_source_control_localizes_displacement():
    data=json.loads((ROOT/"workcell-web-400-stereo.json").read_bytes())
    for shift in (False,True):
        tri=scene(ROOT/"complex-workcell-001.glb",data["sha256"]["source"],shift)
        left,right=[visible(tri,[.575,1.240,z]) for z in (.0515,.0915)]
        counts=(left & right).reshape(len(X),7,-1).sum(axis=(0,2))
        expected=[1316,1391,1483,2180,598,1391,1316] if shift else [1316,1391,1483,1487,1483,1391,1316]
        assert counts.tolist()==expected
        assert len(Z)==91


def test_square_occlusion_between_corners_and_plane_clip():
    from scripts.workcell_stereo_patch import clear,clip
    cam=np.array([0.,PLANE+1,0.])
    # A narrow shadow crosses a square without covering the centre or any corner.
    tri=np.array([[[.03,PLANE+.5,-.12],[.04,PLANE+.5,-.12],[.04,PLANE+.5,.12]]])
    grid=np.array([-.1,0.,.1])
    assert visible(tri,cam,grid,grid).all()
    assert not clear(tri,cam,.1,grid,grid)[1,1]
    assert clear(tri,cam,.01,grid,grid)[1,1]
    tri[0,0,1]=PLANE-.5
    clipped=clip(tri)
    assert len(clipped)==2 and clipped[:,:,1].min()>=PLANE
    assert clear(clip(tri-[0,1,0]),cam,.1,grid,grid).all()


def test_patch_source_is_subset_of_point_visibility():
    from scripts.workcell_stereo_patch import clear,clip
    data=json.loads((ROOT/"workcell-web-400-stereo-patch.json").read_bytes())
    tri=scene(ROOT/"complex-workcell-001.glb",data["sha256"]["source"])
    blockers=clip(tri)
    shared=np.ones((len(X),len(Z)),bool)
    for z in (.0515,.0915):
        cam=np.array([.575,1.240,z])
        point=visible(tri,cam)
        np.testing.assert_array_equal(clear(blockers,cam,0),point)
        patch=clear(blockers,cam)
        assert not (patch & ~point).any()
        shared &= patch
    assert shared.sum()==data["rows"][0]["source"]==7035
