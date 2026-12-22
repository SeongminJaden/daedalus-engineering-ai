"""Fixed four-origin XY rectangle at the registered arch family's midpoint Z."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import json

from . import embodiment_cartesian_family_gain as family

wall = family.single.wall
SOURCE = ("embodiment-cartesian-family-gain-v1.json",
          "99db0b4647265b1cb30ece22c7588558c4b41b71069c947abd1fd3d9d4ff2289")
LOCK = "e857ab69f717ece9ec87569871c086c2b8eab168506be1affae28c07338b11b1"
ORIGINS_MM = ((450,180,30),(450,200,30),(475,180,30),(475,200,30))
OFFSETS_MM = ((0,0,0),(5,6,9),(10,6,16),(15,0,21))
PROTOCOL_SHA256 = "bea43f06b5c1a14cc7b2303fd8613694136a673350f070d0e670743cb4ef1a12"


def protocol():
    targets=[[[a+b for a,b in zip(origin,off,strict=True)] for off in OFFSETS_MM] for origin in ORIGINS_MM]
    return dict(origins_mm=ORIGINS_MM,offsets_mm=OFFSETS_MM,targets_base_mm=targets,
                gains=[36,12],gain_decision_sha256=LOCK,shapes_mm=family.single.SHAPES,policies=family.single.POLICIES,
                task_generator_sha256=family.GENERATOR_SHA,ik=family.paths.PROTOCOL,
                duration_rule="2x 4mm sampled torque-bound minimum shared across segments, 21 samples per segment",
                plant_hz=800,control_hz=40,phase=0,payload_kg=0,
                replacement_rule="Keep every origin; retain IK and retiming failures.")


def evaluate(job):
    dims,route,name=job
    row=family.candidate((dims,(36,12),route,name))
    if row["run"] is None:
        return dict(**row,structural=None)
    arm=wall.section_arm(family.bc._changed_forearm_length(family.bc.build_arm(),.02),dims)
    beam=wall.structure.section(arm)
    trace=wall.structure.replay(arm,route["policies"][name],row["segment_s"],row["run"],beam)
    wall.refinement.verify_peaks(trace)
    return dict(**row,beam=beam,structural=dict(sha256=family.digest(trace),peaks=trace["peaks"],
                sample_count=len(trace["samples"]),max_elbow_residual_nm=trace["max_elbow_residual_nm"],
                max_deadline_discrepancy_m=trace["max_deadline_discrepancy_m"]))


def study():
    plan=protocol()
    load=family.base.retime.policy.segments.load
    src=load(*SOURCE)
    if (family.digest(plan)!=PROTOCOL_SHA256 or family.digest(src["decision"])!=LOCK
        or src["decision_sha256"]!=LOCK or any(c["selected"]!=[36,12] for c in src["decision"]["choices"].values())
        or sha256(Path(family.bc.__file__).read_bytes()).hexdigest()!=family.GENERATOR_SHA
        or tuple(family.bc.FAMILIES["held_out"]["arch"])!=OFFSETS_MM):
        raise ValueError("Changed task plan, generator or gain lock")
    teacher,checkpoint=load(*family.TEACHER),load(*family.CHECKPOINT)
    family.bc.verify(teacher)
    family.bc.verify(checkpoint)
    if teacher["content_sha256"]!=src["teacher_sha256"] or checkpoint["content_sha256"]!=src["checkpoint_sha256"]:
        raise ValueError("Changed policy")
    references=[]
    for targets in plan["targets_base_mm"]:
        xyz=[[x/1000 for x in point] for point in targets]
        task=dict(family="arch",split="held_out",xyz_m=xyz,task_id=family.digest(["arch",xyz]))
        references.append(family.make_reference(task,teacher,checkpoint))
    with ProcessPoolExecutor(max_workers=4) as pool:
        runs=list(pool.map(evaluate,[(s,r,n) for r in references for s in family.single.SHAPES for n in family.single.POLICIES]))
    return dict(schema="daedalus.cartesian_arch_origins.v1",protocol=plan,protocol_sha256=PROTOCOL_SHA256,
                sources=dict((SOURCE,family.TEACHER,family.CHECKPOINT)),teacher_sha256=src["teacher_sha256"],
                checkpoint_sha256=src["checkpoint_sha256"],references=references,runs=runs,
                scope="Four additional translations within one previously tested synthetic family. Fixed before IK and replay. "
                      "No training/demo episodes, changes to registry, gain or target selection from outcomes. "
                      "Unloaded rigid feedback and instantaneous clamped forearm beam samples; no continuous, strength or hardware guarantee.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
