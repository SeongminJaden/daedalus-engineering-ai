"""Export paired synthetic policy evidence without inventing missing outcomes."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "docs/physical_ai"
SOURCE = "embodiment-stratified-lattice-transfer-v1.json"
SOURCE_SHA = "13113ba0873498c59b714fd556df8b655b05dbccd80cc8a13ccafa3d193a017c"


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(encode(value)).hexdigest()


def read(root, name, expected):
    raw = (root / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Changed source: " + name)
    return json.loads(raw)


def export(root=ROOT):
    doc = read(root, SOURCE, SOURCE_SHA)
    registration = doc["registration"]
    p = registration["body"]
    if digest(p) != registration["sha256"]:
        raise ValueError("Changed paired registration")
    for name, expected in p["sources"].items():
        read(root, name, expected)
    group = digest(["stratified-lattice-evaluation", registration["sha256"], p["starts"]])
    records, executions = [], {}
    models = dict(frozen=p["model_sha256"], combined=p["combined_model_sha256"])
    for height in p["standoff_mm"]:
        case = doc["cases"][str(height)]
        if case["status"] != "evaluated":
            raise ValueError("Missing sealed stratum")
        seal = case["registration"]
        cp = seal["body"]
        if digest(cp) != seal["sha256"] or cp["paired_registration_sha256"] != registration["sha256"]:
            raise ValueError("Changed stratum registration")
        for row in case["rows"]:
            start = row["start"]
            if start not in p["starts"]:
                raise ValueError("Unregistered release")
            if set(row["policies"]) != set(models):
                raise ValueError("Incomplete policy roster")
            for method, model in models.items():
                decision = row["policies"][method]
                key = decision["execution"]
                witness = row["executions"].get(key) if key else None
                action = decision["action"]
                if key and (not witness or witness["start"] != start
                            or witness["action"]["command_m"] != action["command_m"]):
                    raise ValueError("Unmatched command witness")
                assessment = witness["assessment"] if witness else None
                run = witness["run"] if witness else None
                trace = None
                if run is not None:
                    trace = run["trace_sha256"]
                    if (digest(run["trace"]) != trace or assessment["trace_sha256"] != trace
                            or assessment["passed"] != decision["physical_passed"]):
                        raise ValueError("Changed physical trace")
                    entry = dict(design_sha256=start["identity"]["arm_sha256"],
                                 release_sha256=start["release_sha256"],
                                 goal_m=cp["selected_goal_m"], metrics=assessment["metrics"],
                                 passed=assessment["passed"], source_execution_key=key)
                    if trace in executions and executions[trace] != entry:
                        raise ValueError("Conflicting trace identity")
                    executions[trace] = entry
                elif decision["physical_passed"] is not None:
                    raise ValueError("Physical verdict without a trace")
                record = dict(group_id=group, standoff_mm=height, goal_m=cp["selected_goal_m"],
                              design=start["identity"], release_sha256=start["release_sha256"],
                              policy=method, model_sha256=model, status=decision["status"],
                              action=action, forecast_margins=assessment["forecast_margins"] if assessment else None,
                              trace_sha256=trace, physical_passed=decision["physical_passed"],
                              source_execution_key=key)
                records.append(dict(record, record_id=digest([group, height, start, model])))
    if len({r["record_id"] for r in records}) != len(records) or len(executions) != doc["unique_plant_runs"]:
        raise ValueError("Duplicate records or inconsistent execution count")
    result = dict(schema="daedalus.stratified_episode_evidence.v1", source_sha256=SOURCE_SHA,
                  registration_sha256=registration["sha256"], group_id=group,
                  split="exploratory_evaluation", training_allowed=False, hardware_measurements=None,
                  protocol={k: p[k] for k in ("ticks", "rates_hz", "payload_kg", "caps", "limits")},
                  records=records, executions=executions,
                  scope="Reused synthetic evaluation. Shared commissioning releases and fixture selection "
                        "prevent treating rows as independent training or test samples.")
    return dict(result, content_sha256=digest(result))


def validate(document, root=ROOT):
    if encode(document) != encode(export(root)):
        raise ValueError("Export differs from pinned evidence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate", type=Path)
    args = parser.parse_args()
    if args.validate:
        validate(json.loads(args.validate.read_bytes()))
        print("Verified stratified episode evidence")
    else:
        print(encode(export()).decode())
