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
