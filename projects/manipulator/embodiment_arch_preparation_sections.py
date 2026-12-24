"""Screen a fixed equal-perimeter section roster for the first arch preparation."""
import json
import numpy as np
from . import embodiment_arch_preparation_wall as wall

SHA = "7fb401b95e42c5b7f3954daef242927a66489dad2c1370aec3257c3747b46edd"
ARCHIVE = wall.ARCHIVE.with_name("embodiment-arch-preparation-sections-v1.json")
ENVELOPE_MM = (60, 80)
TRIALS = ((40,80,3.5), (60,60,3.5), (35,85,3.5))


def within_envelope(dims):
    width, height, thickness = dims
    return 0 < 2*thickness < min(width,height) and width <= ENVELOPE_MM[0] and height <= ENVELOPE_MM[1]


def evaluate(arm, props, baseline, source):
    measure = wall.physics.schedule.stock_evaluator(arm)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm")
    rows = []
    for saved in baseline:
        i = saved["index"]
        q = np.array(saved["q_rad"])
        load = wall.physics.gravity.static_at(arm,props["beam"],elbow,q,source["payload_kg"])
        pairs = measure(dict(tick=i,q_rad=q.tolist()))["pairs"]
        checks = wall.straight.preparation.checks(arm,q,load,pairs,source["limits"])
        rows.append(dict(index=i,q_rad=q.tolist(),load=load,checks=checks,pair_count=len(pairs),
                         min_gap_mm=min(p["distance_mm"] for p in pairs),stock_sha256=wall.parent.bc._digest(pairs),
                         failed_pairs=[p for p in pairs if p["status"]!="positive_gap"]))
    return rows


def candidate(dims, props, rows, reused):
    objectives = [props["beam"]["mass_kg"]]
    objectives.extend(max(r["load"][k] for r in rows) for k in ("torque_nm","stress_pa","displacement_m"))
    summary = wall.waypoint.summarize(rows)
    return dict(dimensions_mm=dims,properties=props,objectives=objectives,summary=summary,
                eligible=summary["sampled_pass"],status="assessed",min_gap_mm=min(r["min_gap_mm"] for r in rows),
                reused_from=reused,rows=None if reused else rows)


def frontier(records):
    def dominates(a,b):
        return all(x<=y for x,y in zip(a,b,strict=True)) and any(x<y for x,y in zip(a,b,strict=True))
    return [name for name,r in records.items() if r["status"]=="assessed" and not any(
        other["status"]=="assessed" and dominates(other["objectives"],r["objectives"]) for other in records.values())]


def audit():
    pin = wall.parent.prior.source.pinned
    previous = pin(wall.ARCHIVE,SHA)
    source = pin(wall.straight.ARCHIVE,wall.waypoint.SHA)
    morph = pin(wall.parent.ARCHIVE,wall.straight.SHA)
    if previous["sources"][wall.straight.ARCHIVE.name] != wall.waypoint.SHA or source["source_sha256"] != wall.straight.SHA:
        raise ValueError("Incompatible preparation sources")
    cases = {}
    for name,baseline in source["cases"].items():
        orig = wall.parent.bc._changed_forearm_length(wall.parent.bc.build_arm(),morph["cases"][name]["forearm_change_m"])
        old = previous["cases"][name]
        if wall.properties(orig)!=old["control"] or baseline["design_sha256"]!=old["control"]["design_sha256"]:
            raise ValueError("Unexpected original design")
        records = {"original":candidate((50,70,4),old["control"],baseline["rows"],wall.straight.ARCHIVE.name),
                   "thicker":candidate((50,70,4.5),old["revised"],old["rows"],wall.ARCHIVE.name)}
        for dims in TRIALS:
            label = "x".join(map(str,dims))
            if not within_envelope(dims):
                records[label] = dict(dimensions_mm=dims,status="outside_assumed_envelope",eligible=False,objectives=None,rows=None)
                continue
            arm = wall.section_arm(orig,dims)
            props = wall.properties(arm)
            records[label] = candidate(dims,props,evaluate(arm,props,baseline["rows"],source),None)
        eligible = {k:r for k,r in records.items() if r["eligible"]}
        cases[name] = dict(candidates=records,demand_frontier=frontier(records),eligible_frontier=frontier(eligible))
    return dict(schema="daedalus.arch_preparation_sections.v1",sources={wall.ARCHIVE.name:SHA,
                wall.straight.ARCHIVE.name:wall.waypoint.SHA,wall.parent.ARCHIVE.name:wall.straight.SHA},
                cases=cases,envelope_width_height_mm=ENVELOPE_MM,
                minimize=["forearm_mass_kg","peak_holding_nm","peak_stress_pa","peak_displacement_m"],
                **{k:source[k] for k in ("task","policy_sha256","payload_kg","limits","rest_fixture_sha256")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
