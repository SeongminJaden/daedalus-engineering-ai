import json
import pytest
from projects.manipulator import embodiment_joint_interface_input as contract


def test_draft_is_pinned_and_entirely_unresolved():
    doc=contract.draft()
    assert doc==json.loads((contract.ROOT/"embodiment-joint-interface-input-v1.json").read_text())
    result=contract.validate(doc)
    assert result["status"]=="unresolved" and set(result["unresolved"])=={"proximal","distal"}
    assert all(len(missing)==5 for missing in result["unresolved"].values())


def test_source_backed_inapplicability_only_resolves_one_field():
    doc=contract.draft()
    doc["endpoints"]["proximal"]["inputs"]["fastening_pattern"]={"applicable":False,"source_ref":"test fixture"}
    result=contract.validate(doc)
    assert result["status"]=="unresolved" and len(result["unresolved"]["proximal"])==4


def test_complete_synthetic_fixture_is_structurally_accepted():
    doc=contract.draft()
    for end in doc["endpoints"].values():
        source="synthetic test fixture only"
        end["inputs"]={
            "component":dict(part_and_revision="fixture motor rev A",mating_face_id="output face",source_ref=source),
            "placement":dict(face_to_joint=[[1.,0.,0.,0.],[0.,1.,0.,0.],[0.,0.,1.,0.],[0.,0.,0.,1.]],source_ref=source),
            "attachment":dict(profile_drawing_feature="fixture flange",axial_min_m=-.001,axial_max_m=.003,source_ref=source),
            "pilot_or_bearing_seat":dict(applicable=False,source_ref=source),
            "fastening_pattern":dict(applicable=True,holes=[dict(center_face_m=[0.,.01,0.],diameter_m=.006,depth_m=.009)],source_ref=source),
        }
    assert contract.validate(doc)==dict(status="inputs_recorded",unresolved={"proximal":[],"distal":[]})


@pytest.mark.parametrize("edit",["missing","mass","identity","frame","reflection","no_source","depth"])
def test_invalid_fields_rejected(edit):
    doc=contract.draft()
    row=doc["endpoints"]["proximal"]
    inputs=row["inputs"]
    if edit=="missing":
        del inputs["component"]
    elif edit=="mass":
        doc["assembled_mass_kg"]=1
    elif edit=="identity":
        doc["design_sha256"]="other"
    elif edit=="frame":
        row["joint_frame_in_forearm_at_zero"][0][3]=1
    elif edit=="reflection":
        inputs["placement"]=dict(source_ref="test",face_to_joint=[[-1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]])
    elif edit=="no_source":
        inputs["pilot_or_bearing_seat"]={"applicable":False}
    else:
        inputs["pilot_or_bearing_seat"]=dict(applicable=True,feature="pilot",diameter_m=.01,depth_m=-1,source_ref="test")
    with pytest.raises(ValueError):
        contract.validate(doc)
