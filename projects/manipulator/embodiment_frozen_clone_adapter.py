"""Deterministic, stateless XYZ displacement inference for one frozen synthetic clone."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from . import embodiment_behavior_clone as bc
from .embodiment_demo import _unique_fields
from .embodiment_policy import ACTION, OBSERVATION

ROOT = Path(__file__).resolve().parents[2]/"docs/physical_ai"
CHECKPOINT_FILE_SHA = "713d6737b22be002b5be3faa1cdd6d7592b7a3b17f5fc038917d16603b9e9c1e"
PROTOCOL = dict(schema="daedalus.frozen_clone_adapter.v1",observation=OBSERVATION,action=ACTION,
                observation_shape=[2,3],weights_shape=[3,3],action_shape=[3],dtype="float64",
                mapping="(goal_xyz - tool_xyz) @ weights",normalization="identity",state="stateless")
PROTOCOL_SHA = '21bd7fdfe96644bbc72c4d83e28ef312b4ebcb7465fd53c884f33b18d694d3c4'


def contract(checkpoint_path=None):
    raw = (ROOT/bc.CHECKPOINT if checkpoint_path is None else Path(checkpoint_path)).read_bytes()
    if sha256(raw).hexdigest()!=CHECKPOINT_FILE_SHA:
        raise ValueError("Unexpected checkpoint file")
    cp = json.loads(raw,object_pairs_hook=_unique_fields)
    bc.verify(cp)
    if (cp["content_sha256"]!=bc.CHECKPOINT_SHA or bc._digest(PROTOCOL)!=PROTOCOL_SHA
            or any(cp[key]!=PROTOCOL[key] for key in ("observation","action","mapping"))
            or np.shape(cp["weights"])!=(3,3)):
        raise ValueError("Unsupported checkpoint or adapter protocol")
    return dict(protocol=PROTOCOL,protocol_sha256=PROTOCOL_SHA,checkpoint_file_sha256=CHECKPOINT_FILE_SHA,
                checkpoint_sha256=cp["content_sha256"],weights=cp["weights"],weights_sha256=bc._digest(cp["weights"]))


def xyz(value):
    if not isinstance(value,list) or len(value)!=3 or any(type(x) not in (int,float) for x in value):
        raise ValueError("Expected three finite XYZ coordinates")
    try:
        valid = all(math.isfinite(x) for x in value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError("Coordinates exceed finite float64 range")
    return np.asarray(value,dtype=np.float64)


def infer(request, *, checkpoint_path=None):
    spec = contract(checkpoint_path)
    keys = {"schema","contract_sha256","tool_xyz","goal_xyz","request_sha256"}
    if (not isinstance(request,dict) or set(request)!=keys or request["schema"]!="daedalus.clone_request.v1"
            or request["contract_sha256"]!=bc._digest(spec)
            or request["request_sha256"]!=bc._digest({k:v for k,v in request.items() if k!="request_sha256"})):
        raise ValueError("Invalid request or incompatible contract")
    tool,goal = xyz(request["tool_xyz"]),xyz(request["goal_xyz"])
    with np.errstate(over="ignore",invalid="ignore"):
        delta = np.subtract(goal,tool) @ np.asarray(spec["weights"])
        command = tool+delta
    if not np.isfinite([delta,command]).all():
        raise ValueError("Nonfinite policy output")
    return dict(schema="daedalus.clone_response.v1",request_sha256=request["request_sha256"],
                contract_sha256=request["contract_sha256"],tool_delta_xyz_m=delta.tolist(),
                command_target_xyz_m=command.tolist())


def make_request(tool_xyz,goal_xyz):
    xyz(tool_xyz)
    xyz(goal_xyz)
    base = dict(schema="daedalus.clone_request.v1",contract_sha256=bc._digest(contract()),
                tool_xyz=tool_xyz,goal_xyz=goal_xyz)
    return dict(**base,request_sha256=bc._digest(base))


def example():
    from . import embodiment_arch_trace_demo as demo
    trace = demo.ingest(ROOT/"embodiment-arch-trace-demo-v1.json")
    sample = trace["samples"][2]
    req = make_request(sample["observed_tool_m"],sample["goal_m"])
    res = infer(req)
    if res["command_target_xyz_m"]!=sample["commanded_tool_m"]:
        raise ValueError("Policy disagrees with frozen source command")
    return dict(contract=contract(),request=req,response=res,knot=sample["knot"],source_ik_success=sample["ik_success"],
                synthetic_source_sha256=trace["content_sha256"],source_split=trace["split"])


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("request_file",nargs="?",help="JSON request; omit to emit verified example")
    args = cli.parse_args()
    result = infer(json.loads(Path(args.request_file).read_bytes(),object_pairs_hook=_unique_fields)) if args.request_file else example()
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
