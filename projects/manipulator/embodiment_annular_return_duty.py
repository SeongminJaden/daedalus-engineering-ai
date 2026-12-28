"""Recompute strict paired batch decisions with the achieved segmented station return."""
import json
import math

from . import embodiment_annular_batches as batches

duty = batches.margin.inverse.duty
io = duty.io
RETURN = ("embodiment-annular-return-v1.json",
          "8e9fd405abd8229e20cb174a6c2a750440824868317a8525186b7f03bea9bbb9")
BASE = ("embodiment-annular-batches-v1.json",
        "2a476c781f59681d744143f07aa3d022b24bdd1dc3977b358431ef67a6d75fab")
CONTEXT = "arc_and_precise_arbor"
FIELDS = ("q_rad", "qd_rad_s", "reference_q_rad")


def state(row):
    return {k: row[k] for k in FIELDS}


def task_moments(doc, ep, arm, ret=None):
    ids = ep["setup_traces"] + ep["task_traces"]
    summaries = {}
    previous = None
    for h in ids:
        trace = doc["traces"][h]
        rows = trace["samples"]
        if (trace["arm"] != arm or trace["task"] != ep["task"] or not all(trace["checks"].values())
                or previous is not None and state(rows[0]) != previous):
            raise ValueError("Task trace or handoff mismatch")
        if previous is None and io.digest(state(rows[0])) != ep["commissioning_release_sha256"]:
            raise ValueError("Incorrect commissioning release")
        summaries[h] = duty.work.summarize(rows, h)
        previous = state(rows[-1])
    if ret is not None:
        run = ret["run"]
        h = run["trace_sha256"]
        if (ret["design"] != doc["designs"][arm] or ret["predecessor_trace_sha256"] != ids[-1]
                or ret["start"] != previous or state(run["trace"][0]) != previous
                or ep["arm_sha256"] != ret["design"]["arm_sha256"] or not ret["passed"]
                or not all(ret["checks"].values()) or run["trace"][-1]["tick"] != 64):
            raise ValueError("Unqualified or incompatible return")
        summaries[h] = duty.work.summarize(run["trace"], h)
        if summaries[h] != ret["duty"]:
            raise ValueError("Return duty differs from trace")
        ids = ids + [h]
    return duty.moments(ids, summaries)


def report(root=io.ROOT):
    ret, base, doc = [io.read(root, *ref) for ref in (RETURN, BASE, duty.work.SOURCE)]
    if (any(ret[k] != v for k,v in doc["protocol"].items()) or not base["include_index_setup"]
            or base["batch_sizes"] != list(batches.SIZES)):
        raise ValueError("Different physical or batch protocol")
    caps = base["limits_nm"]
    old = base["scenarios"][CONTEXT]
    results = {}
    for arm in doc["designs"]:
        key = arm+"/segmented"
        pair = doc["option_episodes"][key]
        ep = {k:doc["episodes"][v] for k,v in pair.items()}
        arbor = task_moments(doc, ep["arbor"], arm)
        index = task_moments(doc, ep["annular"], arm, ret["cases"][arm])
        gate = doc["decisions"][CONTEXT]["outcomes"][key]["joint"]
        if gate != old["paired_task_gates"][key]:
            raise ValueError("Changed precision gate")
        counts = [batches.best_counts(arbor,index,caps,n) for n in batches.SIZES]
        budgets = {}
        for label, scale in batches.SCALES.items():
            feasible = [n for n,c in zip(batches.SIZES,counts) if gate=="passed" and c[0]<=scale**2]
            prior = [n for n,w in zip(batches.SIZES,old["budgets"][label]["winners"]) if w==key]
            budgets[label] = dict(multiplier=float(scale), eligible_sizes=feasible,
                                  prior_selected_sizes_without_return=prior)
        results[key] = dict(paired_precision_gate=gate, precision_evidence=doc["decisions"][CONTEXT]["outcomes"][key],
                            arbor=arbor,index_with_return=index,
                            half_count_mix=duty.envelope(arbor,index,.5,.5)["midpoint"],
                            continuous_duty_minimum=batches.margin.minimum(arbor,index,caps),
                            best_index_counts=[v[1] for v in counts], required_multipliers=[math.sqrt(v[0]) for v in counts],
                            budgets=budgets)
    return dict(schema="daedalus.annular-return-duty.v1",sources=dict([RETURN,BASE,duty.work.SOURCE]),
                batch_sizes=list(batches.SIZES), rms_limits_nm=caps, context=CONTEXT, results=results,
                scope="Indexing includes the achieved approach, hold, four forward segments and one direct "
                      "return to the station reference. Arbor starts independently from its commissioning release. "
                      "Each counted instance starts separately. Return does not reproduce a reset or transfer "
                      "to arbor. Repositioning, idle, thermal limits and sustainable batch rates remain unknown.")


if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
