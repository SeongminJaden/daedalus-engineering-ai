import pytest
from projects.manipulator import embodiment_translation_split_audit as audit


def task(name,split,points):
    return dict(family=name,split=split,xyz_m=points,task_id=audit.family.digest([name,points]))


def test_translated_copy_under_another_family_is_detected():
    a=task("a","train",[[.1,.2,.3],[.12,.22,.31]])
    b=task("another","held_out",[[.9,-.2,0],[.92,-.18,.01]])
    with pytest.raises(ValueError,match="Translation-equivalent"):
        audit.audit([a,b])
    b["split"]="train"
    data=audit.audit([a,b,a])
    assert (data["record_count"],data["distinct_placements"],data["distinct_shapes"])==(3,2,1)


def test_preserve_small_path_changes_and_validate_registered_sources():
    assert audit.shape_key([[0,0,0],[.02,0,0]])!=audit.shape_key([[1,0,0],[1.0200001,0,0]])
    result=audit.study()
    assert (result["record_count"],result["distinct_placements"],result["distinct_shapes"])==(12,12,4)
    assert sorted((g["split"],len(g["placements"])) for g in result["groups"].values())==[
        ("development",2),("held_out",6),("train",2),("train",2)]
