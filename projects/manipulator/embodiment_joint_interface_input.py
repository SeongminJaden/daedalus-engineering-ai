"""Draft and validate sourced mating inputs for the audited forearm. No CAD operations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .embodiment_demo import _unique_fields

ROOT = Path(__file__).resolve().parents[2]/"docs/physical_ai"
AUDIT = "embodiment-heldout-interface-readiness-v1.json"
AUDIT_SHA = "465d37568faa4c6afd703b45b199c0168d9f52e40c7d49b73f97d27a806ad233"
Text = Annotated[str,Field(min_length=1,pattern=r"\S")]
Length = Annotated[float,Field(gt=0,allow_inf_nan=False)]
Scalar = Annotated[float,Field(allow_inf_nan=False)]


class Fields(BaseModel):
    model_config = ConfigDict(extra="forbid",strict=True,allow_inf_nan=False)


class Component(Fields):
    part_and_revision: Text
    mating_face_id: Text
    source_ref: Text


class Placement(Fields):
    # Column-vector convention: joint_xyz = rotation @ face_xyz + translation_m.
    face_to_joint: list[list[Scalar]]
    source_ref: Text

    @model_validator(mode="after")
    def rigid(self):
        t=np.asarray(self.face_to_joint)
        if (t.shape!=(4,4) or not np.array_equal(t[3],[0,0,0,1])
                or not np.allclose(t[:3,:3].T@t[:3,:3],np.eye(3),atol=1e-9,rtol=0)
                or not np.isclose(np.linalg.det(t[:3,:3]),1,atol=1e-9,rtol=0)):
            raise ValueError("Expected a proper rigid face-to-joint transform")
        return self


class Attachment(Fields):
    profile_drawing_feature: Text
    axial_min_m: Scalar
    axial_max_m: Scalar
    source_ref: Text

    @model_validator(mode="after")
    def extent(self):
        if self.axial_min_m>=self.axial_max_m:
            raise ValueError("Expected ordered axial stock extents")
        return self


class Absent(Fields):
    applicable: Literal[False]
    source_ref: Text


class Seat(Fields):
    applicable: Literal[True]
    feature: Literal["pilot","bearing_seat"]
    diameter_m: Length
    depth_m: Length
    source_ref: Text


class Hole(Fields):
    # Hole centers in local face coordinates, measured from its datum origin.
    center_face_m: Annotated[list[Scalar],Field(min_length=3,max_length=3)]
    diameter_m: Length
    depth_m: Length


class Pattern(Fields):
    applicable: Literal[True]
    holes: Annotated[list[Hole],Field(min_length=1)]
    source_ref: Text


class Inputs(Fields):
    component: Component | None
    placement: Placement | None
    attachment: Attachment | None
    pilot_or_bearing_seat: Seat | Absent | None
    fastening_pattern: Pattern | Absent | None


def draft():
    raw=(ROOT/AUDIT).read_bytes()
    if sha256(raw).hexdigest()!=AUDIT_SHA:
        raise ValueError("Changed interface readiness audit")
    audit=json.loads(raw)
    return dict(schema="daedalus.joint_interface_inputs.v1",audit_sha256=AUDIT_SHA,
                design_sha256=audit["design_sha256"],blank_step_sha256=audit["blank_step_sha256"],
                frame_convention="Column vectors; face_to_joint maps face-local metres into joint coordinates.",
                endpoints={name:dict(joint=entry["joint"]["name"],joint_frame_in_forearm_at_zero=entry["joint_frame_in_forearm_at_zero"],
                inputs=dict.fromkeys(Inputs.model_fields)) for name,entry in audit["endpoints"].items()})


def validate(doc):
    expected=draft()
    if not isinstance(doc,dict) or set(doc)!=set(expected) or any(doc[k]!=expected[k] for k in expected if k!="endpoints"):
        raise ValueError("Unexpected schema or design lineage")
    ends=doc["endpoints"]
    if not isinstance(ends,dict) or set(ends)!=set(expected["endpoints"]):
        raise ValueError("Require both audited endpoints")
    missing={}
    for name,ref in expected["endpoints"].items():
        row=ends[name]
        if (not isinstance(row,dict) or set(row)!=set(ref) or row["joint"]!=ref["joint"] or
                json.dumps(row["joint_frame_in_forearm_at_zero"])!=json.dumps(ref["joint_frame_in_forearm_at_zero"])):
            raise ValueError("Changed audited joint or frame")
        inputs=Inputs.model_validate(row["inputs"])
        missing[name]=[field for field in Inputs.model_fields if getattr(inputs,field) is None]
    return dict(status="unresolved" if any(missing.values()) else "inputs_recorded",unresolved=missing)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("input",nargs="?",help="Validate JSON; omit to emit an empty draft.")
    args=cli.parse_args()
    result=validate(json.loads(Path(args.input).read_bytes(),object_pairs_hook=_unique_fields)) if args.input else draft()
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
