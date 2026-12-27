import numpy as np
import pytest

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_rotation import build
from scripts.review_label_roll_rotation import compare, world, SPOOL


@pytest.fixture(scope="module")
def reference():
    return build()


def test_identity_and_frozen_rotation_control(reference):
    identical=compare(reference)
    assert identical["status"]=="compared"
    assert max(identical["max_vertex_error_mm_by_time"])==0
    doc,data=parse(reference)
    doc["animations"][0]["channels"].pop()
    frozen=compare(encode(doc,data))
    assert frozen["status"]=="compared"
    assert frozen["max_vertex_error_mm_by_time"][0]<1e-8
    assert frozen["max_vertex_error_mm_by_time"][-1]>80


def test_invalid_parent_cycle_rejected(reference):
    doc,data=parse(reference)
    idx=next(i for i,n in enumerate(doc["nodes"]) if n.get("name")==SPOOL)
    doc["nodes"][idx]["children"]=[idx]
    with pytest.raises(ValueError):
        world(doc,data,SPOOL,np.array([0.,1.]))
