"""Authenticated, grouped design inputs and censored motion labels for one continuous route."""
import json
from pathlib import Path

from . import embodiment_stratified_episode_export as fmt

SOURCE = ("embodiment-route-policy-design-v1.json",
          "7588a3e560e4d222b23378ca25110808afa69ec10d4f8403b1f9a318b865bd25")
LABEL = "embodiment-frame-label-roll-loaded-commission-v1.json"
DRAIN = "embodiment-frame-label-drain-handoff-v1.json"
ROLE = "retrospective_development"


def endpoint(ep):
    return dict(goal_error_m=ep["error_m"],checks=ep["checks"],eligible=ep["eligible"],
                holding_torque_nm=ep["load"]["torque_nm"],stress_pa=ep["load"]["stress_pa"])


def export(root=fmt.ROOT):
    decision = fmt.read(root,*SOURCE)
    evidence = {name:fmt.read(root,name,sha) for name,sha in decision["sources"].items()}
    label,drain = evidence[LABEL],evidence[DRAIN]
    p = decision["protocol"]
    release = fmt.digest(label["release"])
    group = fmt.digest([p["goals_m"],p["payload_kg"],p["ticks_per_mark"],release])
    if label["qualified_end"]!=drain["start"] or drain["registration"]["predecessor_trace"]!=label["run"]["trace_sha256"]:
        raise ValueError("Broken predecessor linkage")
    inputs,outcomes,executions = [],[],{}
    for i,row in enumerate(decision["rows"]):
        design,policy = row["design"],row["policy"]
        episode = fmt.digest([group,row["design_sha256"],p["policy_hashes"][policy]])
        inputs.append(dict(episode_id=episode,group_id=group,design=design,design_sha256=row["design_sha256"],
                           mass_kg=row["mass_kg"],policy=policy,policy_sha256=p["policy_hashes"][policy],
                           achieved_commissioning_release_sha256=release if design=="short" else None))
        marks = []
        for j,mark in enumerate(row["marks"]):
            status = mark["status"]
            static = mark.get("static")
            trace_id = mark.get("trace_sha256")
            cmd = mark.get("command_m")
            if trace_id is not None:
                name,doc = ((LABEL,label),(DRAIN,drain))[j]
                run = doc["run"]
                start = (label["release"],drain["start"])[j]
                end = doc["qualified_end"]
                trace = run["trace"]
                if (fmt.digest(trace)!=trace_id or trace_id!=run["trace_sha256"]
                        or fmt.digest(start)!=mark["start_sha256"] or fmt.digest(end)!=mark["end_sha256"]
                        or any(trace[0][k]!=v for k,v in start.items()) or any(trace[-1][k]!=v for k,v in end.items())
                        or trace_id in executions or status!="passed"):
                    raise ValueError("Invalid or duplicate motion evidence")
                executions[trace_id] = dict(source=name,pointer="/run",start_sha256=mark["start_sha256"],
                    end_sha256=mark["end_sha256"],checks=mark["checks"],tracking_m=mark["tracking_m"],
                    peak_requested_nm=mark["torque_nm"],stress_pa=mark["stress_pa"])
                static = doc["target_static"]
                cmd = doc["actions"][policy]
            marks.append(dict(mark_index=j,source_pointer=f"/rows/{i}/marks/{j}",status=status,
                              start_kind=mark.get("start_kind"),start_sha256=mark.get("start_sha256"),
                              command_m=cmd,endpoint=endpoint(static) if static else None,execution_id=trace_id,
                              dynamic_pass=True if trace_id else None))
        outcomes.append(dict(episode_id=episode,group_id=group,mass_pass=row["mass_pass"],marks=marks,
                             route_eligible=row["mass_pass"] and all(m["dynamic_pass"] is True for m in marks)))
    return dict(schema="daedalus.embodiment.route_policy_dataset.v1",sources={SOURCE[0]:SOURCE[1],**decision["sources"]},
                groups=[dict(group_id=group,role=ROLE,protocol=p,caps=decision["caps"])],
                design_inputs=inputs,route_outcomes=outcomes,executions=executions,registered_selection=decision["selected"],
                conditional_drain_diagnostic=decision["separate_regression_drain_diagnostic"],
                scope="One reused synthetic route. Diagnostic regression at mark two uses the radial predecessor. "
                      "It supplies no continuous regression label. No independent test groups.")


def read_dataset(path, *, role=ROLE, root=fmt.ROOT):
    """Authenticate all rows, nulls, and group assignments against the pinned source tree."""
    if role!=ROLE:
        raise ValueError("This dataset has only a retrospective development group")
    actual = json.loads(Path(path).read_bytes())
    if fmt.encode(actual)!=fmt.encode(export(root)):
        raise ValueError("Dataset differs from authenticated route evidence")
    return actual


if __name__=="__main__":
    print(json.dumps(export(),sort_keys=True,indent=2,allow_nan=False))
