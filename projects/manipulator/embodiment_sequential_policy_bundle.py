"""Export and reload the pinned short-arm sequential policy. Inference requires only NumPy."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

REPORT_SHA = "2b2236a8eb66b160bb221da1ced9dd278a10256a3e6786b3290a28447ba02f12"
MODEL_SHA = "453b8e4a478dc2b9f0af1c5634757ca5c6ebc0186112153a8af9434141102c3b"
BUNDLE_SHA = "dee7d95cbb16bfcdd1031057280f7a8ffd77eae85d9240e6d72cdaa2ad19bc3c"
DEFAULT = Path(__file__).resolve().parent / "../../" / "docs/physical_ai/embodiment-sequential-policy-bundle-v1.json"


def digest(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def pinned(path,sha):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("Unexpected file digest")
    return json.loads(raw)


def export(report_path):
    from scipy.spatial import ConvexHull
    report=pinned(report_path,REPORT_SHA)
    model=report["model"]
    if digest(model)!=MODEL_SHA or report["augmented"]["model_sha256"]!=MODEL_SHA:
        raise ValueError("Wrong augmented policy")
    planes=ConvexHull(np.asarray(model["support"],dtype=np.float64)).equations.tolist()
    return dict(schema="daedalus.sequential_policy_bundle.v1",model=model,model_sha256=MODEL_SHA,
                protocol=dict(frame="arm_base",units="m",dtype="float64",observation=["achieved_tool_xyz","goal_xyz"],
                              mapping="tool + (goal - tool) @ weights",support="max(normal @ delta + offset) <= tolerance",
                              tolerance_m=1e-12,outside_command=None,state="stateless"),
                planes=planes,provenance=dict(source_report_sha256=REPORT_SHA,parent_fit_sha256=report["parent_fit_sha256"],
                    teacher_sha256=report["teacher_sha256"],training_file_sha256=report["training_file_sha256"],
                    added_training_records_sha256=digest(report["extra_training"]),training_samples=report["training_samples"],
                    training_scope="Synthetic teacher displacement labels only"))


class FrozenPolicy:
    def __init__(self,path=DEFAULT):
        bundle=pinned(path,BUNDLE_SHA)
        model=bundle["model"]
        if digest(model)!=MODEL_SHA or bundle["model_sha256"]!=MODEL_SHA:
            raise ValueError("Model digest mismatch")
        self.design_sha256=model["design_sha256"]
        self.weights=np.asarray(model["weights"],dtype=np.float64)
        self.planes=np.asarray(bundle["planes"],dtype=np.float64)
        self.weights.setflags(write=False)
        self.planes.setflags(write=False)
        self.tolerance=bundle["protocol"]["tolerance_m"]

    def issue(self,design_sha256,tool,goal):
        if design_sha256!=self.design_sha256:
            raise ValueError("Wrong execution design")
        for vector in (tool,goal):
            if not isinstance(vector,(list,tuple)) or len(vector)!=3 or any(type(x) not in (float,int) for x in vector):
                raise ValueError("Expected three numeric base-frame coordinates")
        try:
            with np.errstate(over="ignore",invalid="ignore"):
                tool=np.asarray(tool,dtype=np.float64)
                delta=np.subtract(np.asarray(goal,dtype=np.float64),tool)
                distances=self.planes[:,:3]@delta+self.planes[:,3]
                if not np.isfinite(distances).all():
                    raise ValueError("Nonfinite input or hull distance")
                distance=float(np.max(distances))
                command=(tool+delta@self.weights).tolist() if distance<=self.tolerance else None
                if command is not None and not np.isfinite(command).all():
                    raise ValueError("Nonfinite command")
        except OverflowError as exc:
            raise ValueError("Coordinate exceeds float64 range") from exc
        return dict(distance_m=distance,command_m=command)


def verify(bundle_path,report_path):
    report=pinned(report_path,REPORT_SHA)
    policy=FrozenPolicy(bundle_path)
    verified=0
    for row in report["augmented"]["rows"]:
        if row["request"] is None:
            continue
        r=row["request"]
        result=policy.issue(report["model"]["design_sha256"],r["tool_xyz"],r["goal_xyz"])
        if result!=row["gate"]:
            raise ValueError("Archived command or gate distance did not reproduce")
        verified+=1
    if verified!=2:
        raise ValueError("Expected both waypoint requests")
    return dict(exact_archived_requests=verified,bundle_sha256=BUNDLE_SHA,model_sha256=MODEL_SHA)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    modes=parser.add_subparsers(dest="mode",required=True)
    modes.add_parser("export").add_argument("report")
    verify_args=modes.add_parser("verify")
    verify_args.add_argument("report")
    verify_args.add_argument("--bundle",default=DEFAULT)
    infer=modes.add_parser("issue")
    infer.add_argument("design_sha256")
    infer.add_argument("--tool",nargs=3,type=float,required=True)
    infer.add_argument("--goal",nargs=3,type=float,required=True)
    infer.add_argument("--bundle",default=DEFAULT)
    args=parser.parse_args()
    if args.mode=="export":
        output=export(args.report)
    elif args.mode=="verify":
        output=verify(args.bundle,args.report)
    else:
        output=FrozenPolicy(args.bundle).issue(args.design_sha256,args.tool,args.goal)
    print(json.dumps(output,sort_keys=True,indent=2,allow_nan=False))
