"""Simulator-free paired morphology/IK endpoint dataset and source-bound reader."""
import argparse
import json
from pathlib import Path

from . import embodiment_stratified_episode_export as fmt

IK = ("embodiment-frame-cross-length-ik-v1.json", "2db943a32f1e1afcad2cc772f8125f579d860998055b5058f3fb5bcf2a241908")
ROUTE = ("embodiment-frame-route-length-paths-v1.json", "9836d9c135488cd92523505789c84db30493ed85ba386d7f1586de550005c66a")


def export(root=fmt.ROOT):
    ik, route = (fmt.read(root, *source) for source in (IK, ROUTE))
    sources = {**route["sources"], **ik["sources"], **dict((IK, ROUTE))}
    if (ik["sources"].get(ROUTE[0]) != ROUTE[1] or ik["model"] != route["model"]
            or ik["caps"] != route["caps"] or ik["payload_kg"] != route["payload_kg"]):
        raise ValueError("Unmatched route and IK evidence")
    ancestors = {name: fmt.read(root, name, sha) for name, sha in sources.items()
                 if name not in (IK[0], ROUTE[0])}
    prefix = ancestors["embodiment-frame-selected-sequence-v1.json"]
    last = ancestors["embodiment-frame-ceramic-continuation-v1.json"]
    cases = route["cases"]
    group = fmt.digest([prefix["initial"], route["model"], ROUTE])
    tasks, observations, records = {}, {}, []
    state = prefix["initial"]
    for motion, leg in zip(route["motions"], [*prefix["legs"], last], strict=True):
        execution, = {d["execution"] for d in leg["decisions"].values()}
        witness = leg["runs"][execution]
        trace = motion["trace_sha256"]
        if (fmt.digest(witness["run"]["trace"]) != trace or state != witness["start"]
                or fmt.digest(state) != motion["start_sha256"] or fmt.digest(witness["end"]) != motion["achieved_sha256"]
                or witness["command_m"] != motion["command_m"] or leg["goal_m"] != motion["goal_m"]
                or not all(witness["checks"].values()) or trace in observations):
            raise ValueError("Unmatched observed route")
        state = witness["end"]
        mark = motion["mark"]
        tasks[mark] = dict(target_id=fmt.digest([group, mark, motion["goal_m"]]), mark=mark,
                           family="dowel" if mark < 3 else "ceramic", goal_m=motion["goal_m"],
                           issued_command_m=motion["command_m"], short_command_trace_id=trace)
        observations[trace] = dict(recipient="short", design=cases["short"]["design"], checks=witness["checks"],
                                   start_sha256=motion["start_sha256"], end_sha256=motion["achieved_sha256"],
                                   policy_methods=sorted(leg["decisions"]), execution=execution)
    for row in ik["rows"]:
        mark, donor, recipient = row["mark"], row["donor"], row["recipient"]
        task = tasks[mark]
        seed = cases[donor]["legs"][mark-1]["ik"]["retarget_q_rad"]
        if (fmt.digest(seed) != row["donor_reference_sha256"] or row["short_trace_sha256"] != task["short_command_trace_id"]
                or row["command_m"] != task["issued_command_m"] or row["design"] != cases[recipient]["design"]):
            raise ValueError("Unmatched transfer reference")
        for k in ik["budgets"]:
            endpoint = row["budgets"][str(k)]
            condition = dict(group_id=group, target_id=task["target_id"], recipient=recipient, donor=donor,
                             recipient_design=cases[recipient]["design"], donor_design=cases[donor]["design"],
                             seed_sha256=fmt.digest(seed), seed_q_rad=seed, ik_iteration_budget=k)
            failures = sorted(gate for gate, passed in endpoint["checks"].items() if not passed)
            if endpoint["passed"] != (not failures):
                raise ValueError("Inconsistent endpoint verdict")
            records.append(dict(record_id=fmt.digest(condition), condition=condition, endpoint=endpoint,
                                failed_gates=failures, dynamic_outcome=None, dynamic_trace_id=None))
    if len({r["record_id"] for r in records}) != 18 or len(records) != 18:
        raise ValueError("Incomplete or duplicated endpoint roster")
    body = dict(schema="daedalus.embodiment.frame_ik_dataset.v1", sources=sources, model=route["model"],
                group_id=group, split="reused_development_evaluation", training_allowed=False,
                split_unit="whole three-mark route including both morphologies and all IK budgets",
                designs={k:dict(sha256=v["design"], modeled_mass_kg=v["mass_kg"]) for k,v in cases.items()},
                payload_kg=ik["payload_kg"], caps=ik["caps"], displacement_limit_m=ik["displacement_limit_m"],
                position_tolerance_m=ik["position_tolerance_m"], tasks=list(tasks.values()),
                short_source_executions=observations, records=records,
                scope="Synthetic reciprocal endpoint predictions. Short observed executions identify the "
                      "source of the shared commands. Each copied or retargeted endpoint has unobserved dynamics.")
    return dict(body, content_sha256=fmt.digest(body))


def validate(document, root=fmt.ROOT):
    if fmt.encode(document) != fmt.encode(export(root)):
        raise ValueError("Dataset differs from pinned evidence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate", type=Path)
    args = parser.parse_args()
    if args.validate:
        validate(json.loads(args.validate.read_bytes()))
        print("Verified paired IK endpoint dataset")
    else:
        print(fmt.encode(export()).decode())
