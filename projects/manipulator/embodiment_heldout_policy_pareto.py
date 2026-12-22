"""Unweighted five-objective comparison using two pinned bench-transfer archives."""
import json
import math

from . import embodiment_heldout_policy_structure as structure

SOURCE = ("embodiment-heldout-policy-structure-v1.json",
          "a5c17cbf92c148aeb91dfe54f040a6ffd9fc3b4a11b7edef571a04b6a07eadf6")
MINIMIZE = ("forearm_mass_kg","peak_root_normal_stress_pa","peak_transverse_deflection_m")
MAXIMIZE = ("teacher_sites_passed","clone_sites_passed")


def dominators(rows):
    vectors = {}
    for row in rows:
        key = row["design_sha256"]
        vector = tuple(row[k] for k in MINIMIZE) + tuple(-row[k] for k in MAXIMIZE)
        if key in vectors or not all(math.isfinite(x) for x in vector):
            raise ValueError("Duplicate design or incomplete objective")
        vectors[key] = vector
    return {key:[other for other,w in vectors.items() if all(x<=y for x,y in zip(w,v))
                 and any(x<y for x,y in zip(w,v))] for key,v in vectors.items()}


def candidate(case, parent):
    digest = structure.retarget.bc._digest
    original = {(name,r["sample"]):r for name,trial in parent["policies"].items() for r in trial["samples"]}
    linked = {(r["policy"],r["sample"]):r for r in case["rows"]}
    if len(linked)!=len(case["rows"]) or set(linked)!=set(original):
        raise ValueError("Incomplete source-site roster")
    for key,r in linked.items():
        src = original[key]
        if (r["parent_row_sha256"]!=digest(src) or r["pose_sha256"]!=digest(src["ik"]["retarget_q_rad"])
                or r["accepted"]!=src["ik"]["success"] or (r["static_response"] is not None)!=r["accepted"]):
            raise ValueError("Changed pose, parent row, or load assessment")
    row = dict(design_sha256=case["design_sha256"],source_design_sha256=case["source_design_sha256"],
               section_case_sha256=digest(case),retarget_case_sha256=digest(parent),
               length_m=case["length_m"],wall_mm=case["wall_mm"],forearm_mass_kg=case["mass_kg"],pose_roster={})
    for name,trial in parent["policies"].items():
        passed = [r["sample"] for r in trial["samples"] if r["passes"]]
        if len(passed)!=trial["passing_sites"]:
            raise ValueError("Inconsistent pass count")
        row[name+"_sites_passed"]=len(passed)
        row["pose_roster"][name]=[dict(sample=r["sample"],pose_sha256=r["pose_sha256"],ik_status=r["ik_status"],
                                       static_assessed=r["accepted"],site_pass=original[(name,r["sample"])]["passes"])
                                  for r in case["rows"] if r["policy"]==name]
    for key,metric in zip(MINIMIZE[1:],("extreme_root_normal_stress_pa","tip_transverse_deflection_m"),strict=True):
        peak=case["peaks"][metric]
        loads=[r["static_response"][metric] for r in case["rows"] if r["static_response"] is not None]
        if not loads or max(loads)!=peak["value"]:
            raise ValueError("Missing or inconsistent peak evidence")
        row[key]=peak["value"]
        row[key+"_witness"]=peak
    return row


def study():
    load=structure.retarget.frozen.load
    beam=load(*SOURCE)
    source=load(*structure.SOURCE)
    if (beam["source_sha256"]!=structure.SOURCE[1] or beam["payload_kg"]!=.25 or
            any(beam[k]!=source[k] for k in ("split","trajectory_group_id","demo_content_sha256",
                                             "teacher_content_sha256","checkpoint_content_sha256")) or beam["split"]!="held_out"):
        raise ValueError("Archives do not share the registered static transfer")
    rows=[]
    for case in beam["cases"]:
        parent,=[c for c in source["cases"] if c["design_sha256"]==case["source_design_sha256"]]
        rows.append(candidate(case,parent))
    expected={(c["forearm_length_m"],wall) for c in source["cases"] for wall in (2,3,4)}
    if len(rows)!=9 or {(r["length_m"],r["wall_mm"]) for r in rows}!=expected:
        raise ValueError("Incomplete section comparison")
    dominated_by=dominators(rows)
    for r in rows:
        r["dominated_by"]=dominated_by[r["design_sha256"]]
    return dict(schema="daedalus.heldout_policy_pareto.v1",structure_sha256=SOURCE[1],retarget_sha256=structure.SOURCE[1],
                trajectory_group_id=source["trajectory_group_id"],split=source["split"],
                demo_file_sha256=source["demo_file_sha256"],teacher_sha256=source["teacher_content_sha256"],
                checkpoint_sha256=source["checkpoint_content_sha256"],payload_kg=beam["payload_kg"],minimize=list(MINIMIZE),
                maximize=list(MAXIMIZE),candidates=rows,frontier=[key for key,others in dominated_by.items() if not others],
                scope="Exploratory reuse of a single held-out trajectory. Policy-specific reach counts from the original "
                      "unloaded 4 mm IK are inherited by each wall. Static 250 g structural peaks cover only accepted "
                      "poses of that length. Full-precision comparisons without scalar weights, material allowables, "
                      "structural verdicts, loaded tracking or hardware validation.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
