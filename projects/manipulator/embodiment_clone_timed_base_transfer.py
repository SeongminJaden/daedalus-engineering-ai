"""Matched inverse dynamics on a frozen timestamped synthetic clone route for four stock designs."""
import json
from . import embodiment_behavior_clone_dynamics as dynamics

BASES = ("embodiment-independent-base-gravity-v1.json", "2ae8acbf9d93453c993f374dc280af5f0b81ca7de57f4a99d1066d82e0104272")
CONTROL = ("embodiment-behavior-clone-dynamics-v1.json", "af4dcbd8491f6e1720c8e406221accf34102f2afdd8c37e2fe937cd2ff44e782")
ORIGIN = [.450, .180, .020]


def study():
    bc = dynamics.bc
    routes = dynamics.load(dynamics.SOURCE,dynamics.SOURCE_SHA)
    catalog = dynamics.load(*BASES)
    control = dynamics.load(*CONTROL)
    task, = [t for t in bc.tasks("development") if t["xyz_m"][0] == ORIGIN and t["family"]=="diagonal_sweep"]
    if (routes["checkpoint_sha256"] != bc.CHECKPOINT_SHA or control["source_sha256"]!=dynamics.SOURCE_SHA
            or control["checkpoint_sha256"]!=bc.CHECKPOINT_SHA or control["density_kg_m3"]!=catalog["density_kg_m3"]
            or control["payload_kg"]!=catalog["payload_kg"] or control["torque_limit_per_joint_nm"]!=dynamics.LIMIT_NM):
        raise ValueError("Frozen policy or dynamics controls mismatch")
    cases=[]
    for delta in (-.02,0.):
        pair, = [p for p in routes["pairs"] if p["task_id"]==task["task_id"] and p["forearm_change_m"]==delta]
        old, = [p for p in control["pairs"] if p["pair_id"]==pair["pair_id"]]
        base, = [p for p in catalog["cases"] if p["forearm_change_m"]==delta]
        ref=bc._changed_forearm_length(bc.build_arm(),delta)
        if not (bc._digest(ref.model_dump(mode="json"))==base["parent_design_sha256"]==old["design_sha256"]==pair["design_sha256"]):
            raise ValueError("Forearm or reference geometry mismatch")
        trajectory=pair["policies"]["learned"]
        records=[]
        for prop in base["base_properties"]:
            arm=ref.model_copy(deep=True)
            arm.link("base_column").genome.section.outer_height_m=prop["height_mm"]/1000
            if bc._digest(arm.model_dump(mode="json"))!=prop["design_sha256"]:
                raise ValueError("Base variant mismatch")
            result=dynamics.assess(arm,pair,"learned")
            if result["trajectory_sha256"]!=old["policies"]["learned"]["trajectory_sha256"]:
                raise ValueError("Reference trajectory mismatch")
            records.append(dict(height_mm=prop["height_mm"],design_sha256=prop["design_sha256"],result=result))
        cases.append(dict(forearm_change_m=delta,source_pair_id=pair["pair_id"],source_design_sha256=pair["design_sha256"],
                          trajectory_sha256=trajectory["trajectory_sha256"],knots=trajectory["knots"],
                          policy_moves=trajectory["moves"],original_90mm_result=old["policies"]["learned"],variants=records))
    return dict(schema="daedalus.clone_timed_base_transfer.v1",sources=dict([BASES,CONTROL,(dynamics.SOURCE,dynamics.SOURCE_SHA)]),
                task=task,checkpoint_sha256=bc.CHECKPOINT_SHA,policy="learned",payload_kg=control["payload_kg"],
                density_kg_m3=control["density_kg_m3"],illustrative_torque_cap_nm=dynamics.LIMIT_NM,
                acceleration_limit_rad_s2=None,subdivisions_per_segment=dynamics.SUBDIVISIONS,cases=cases,
                scope="One synthetic development origin, frozen design-specific clone knots at archived timestamps. "
                      "The same archived rest-to-rest quintic convention applies to each segment. "
                      "Analytic acceleration extrema, sampled inverse dynamics, zero payload, no registered acceleration "
                      "limit. No feedback replay, continuous torque bound, hardware or clearance verdict.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
