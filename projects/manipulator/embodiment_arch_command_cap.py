"""Count requested-torque samples exceeding an explicit symmetric output cap."""
import argparse
import json
import math

from . import embodiment_arch_wall_origins as paired


def counts(commands,joints,cap_nm):
    if type(cap_nm) not in (int,float) or not math.isfinite(cap_nm) or cap_nm<0:
        raise ValueError("Supply a finite nonnegative symmetric cap in N m")
    if not commands or not joints or len(set(joints))!=len(joints):
        raise ValueError("Missing commands or unique joint names")
    for c in commands:
        v=c["requested_nm"]
        if len(v)!=len(joints) or not all(type(x) in (int,float) and math.isfinite(x) for x in v):
            raise ValueError("Invalid requested torque vector")
    result=[]
    for j,name in enumerate(joints):
        values=[c["requested_nm"][j] for c in commands]
        peak=max(range(len(values)),key=lambda i:abs(values[i]))
        n=sum(abs(x)>cap_nm for x in values)
        result.append(dict(joint=name,command_count=len(values),exceed_count=n,exceed_fraction=n/len(values),
                           peak_excess_nm=max(0.,abs(values[peak])-cap_nm),peak_signed_requested_nm=values[peak],
                           peak_command_index=peak,peak_time_s=commands[peak]["time_s"]))
    return result


def study(cap_nm):
    prior=paired.middle.prior
    load=prior.base.retime.policy.segments.load
    first,second=[load(*s) for s in paired.SOURCES]
    identity=paired.compare(first,second)
    g1,=(g for g in first["groups"] if not g["adapted"])
    g2,=(g for g in second["results"] if g["policy"]=="clone")
    tasks=[]
    for meta,group,run in zip(identity["groups"],(g1,g2),(g1["middle_wall_run"],g2["new_run"]),strict=True):
        case,=(c for c in group["cases"] if c["wall_mm"]==3)
        commands=run["commands"]
        if (paired.middle.digest(run)!=case["run_sha256"] or run["failure"] is not None or
            [c["time_s"] for c in commands]!=prior.base.command_times(3*meta["segment_s"])):
            raise ValueError("Unverified or incomplete 40 Hz command history")
        joints=[j["joint"] for j in case["effort"]["joints"]]
        tasks.append(dict(task_id=meta["task_id"],record_id=meta["record_id"],origin_m=meta["origin_m"],
                          design_sha256=case["design_sha256"],reference_sha256=meta["reference_sha256"],
                          run_sha256=case["run_sha256"],commands_sha256=paired.middle.digest(commands),
                          joints=counts(commands,joints,cap_nm)))
    return dict(schema="daedalus.arch_command_cap.v1",sources=dict(paired.SOURCES),cap_nm=cap_nm,
                split=identity["split"],policy=identity["policy"],checkpoint_sha256=identity["checkpoint_sha256"],
                seed_sha256=identity["seed_sha256"],tasks=tasks,
                scope="Hypothetical ±cap on requested output torque in two archived 3 mm arch traces. "
                      "Fractions count command updates, without weighting by hold length. "
                      "No modified-command replay or inferred tracking outcome. Shelf lacks full command history.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cap-nm",required=True,type=float)
    print(json.dumps(study(parser.parse_args().cap_nm),sort_keys=True,indent=2,allow_nan=False))
