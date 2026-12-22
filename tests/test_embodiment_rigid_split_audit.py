import pytest
from projects.manipulator import embodiment_rigid_split_audit as audit

POINTS=[[0,0,0],[1,0,0],[0,2,0],[0,0,3]]


def record(points,name,split):
    return dict(xyz_m=points,family=name,split=split,task_id=audit.prior.family.digest([name,points]))


def test_rotated_reversed_copy_reports_both_sources():
    other=[[5-y,3+x,9+z] for x,y,z in reversed(POINTS)]
    result=audit.audit([record(POINTS,"first","train"),record(other,"renamed","held_out")])
    assert not result["passes"] and result["distinct_placements"]==2
    group,=result["cross_split_shape_ids"]
    assert [r["xyz_m"] for r in result["groups"][group]]==[POINTS,other]


def test_handedness_repeats_and_no_resampling():
    key=audit.fingerprint
    assert key(POINTS)!=key([[-x,y,z] for x,y,z in POINTS])
    assert key(POINTS[:3])==key([[-x,y,z] for x,y,z in POINTS[:3]])
    assert key(POINTS)!=key(POINTS[:1]+POINTS)
    near=[p[:] for p in POINTS]
    near[-1][2]+=1e-12
    assert key(POINTS)!=key(near)
    assert key([[1,2,3]]*3)==key([[4,5,6]]*3)
    with pytest.raises(ValueError):
        key([[True,2,3],[4,5,6]])


def test_registered_sources():
    result=audit.study()
    assert result["passes"] and len(result["sources"])==3
    assert (result["record_count"],result["distinct_placements"],result["distinct_shapes"])==(12,12,4)
