"""Registered shelf wall-by-length-by-policy comparison on matched 2x clocks."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_cartesian_shelf_wall as wall

SOURCE = ("embodiment-cartesian-shelf-wall-v1.json",
          "352b7e694e5a5a2a788fe81fb55fb72a27c02064cb50b839cc1997b5c7443261")
METRICS = ("intermediate_error_m","final_error_m","peak_requested_nm","peak_stress_pa","tip_displacement_m")


def evaluate(c, route, archived, baseline, design, existing):
    name, thickness = c["policy"], design["wall_mm"]
    bc = wall.base.retime.policy.learned.bc
    ref = bc._changed_forearm_length(bc.build_arm(),c["forearm_delta_m"])
    arm = wall.section_arm(ref,(50,70,thickness))
    trial, props = route["policies"][name], wall.structure.section(arm)
    sha = wall.digest(arm.model_dump(mode="json"))
    inertia = wall.link_inertia(arm.link("forearm"),2700.).tolist()
    if (wall.digest(ref.model_dump(mode="json")) != c["design_sha256"]
        or wall.digest(trial) != c["reference_sha256"] or design["design_sha256"] != sha
        or props["mass_kg"] != design["mass_kg"] or inertia != design["inertia_com_kg_m2"]):
        raise ValueError("Changed arm properties or frozen reference")
    dt = archived["segment_s"]
    cell = dict(record_id=c["record_id"],forearm_delta_m=c["forearm_delta_m"],policy=name,
                task_id=c["task_id"],reference_sha256=c["reference_sha256"],base_design_sha256=c["design_sha256"],
                design_sha256=sha,wall_mm=thickness,beam=props,segment_s=dt,
                knot_statuses=c["knot_statuses"],retiming_status=c["retiming"]["status"])
    if archived["runs"] is None or baseline["runs"] is None or dt is None:
        return dict(**cell,origin="unassessed_reference",runs=None)
    if dt != baseline["segment_s"] or dt != 2*c["retiming"]["minimum_common_segment_s"]:
        raise ValueError("Changed baseline duration")
    if existing is not None:
        if (name!="clone" or existing["design_sha256"]!=sha or existing["beam"]!=props
            or [r["plant_hz"] for r in existing["runs"]] != [400,800]):
            raise ValueError("Changed long-clone evidence")
        return dict(**cell,origin="previous_wall_archive",runs=existing["runs"])
    runs = []
    for beam,feedback in zip(archived["runs"],baseline["runs"],strict=True):
        hz = beam["plant_hz"]
        if wall.digest(feedback)!=beam["source_run_sha256"] or feedback["plant_hz"]!=hz:
            raise ValueError("Changed baseline feedback")
        if thickness == 4:
            if sha != c["design_sha256"] or props != c["beam"]:
                raise ValueError("Changed baseline section")
        else:
            feedback = wall.base.replay(arm,trial,dt,hz,hold_acceleration=wall.structure.slowing.shelf.position.position_acceleration)
            beam = wall.structure.replay(arm,trial,dt,feedback,props)
        wall.refinement.verify_peaks(beam)
        if feedback["sites"][0] != baseline["runs"][len(runs)]["sites"][0]:
            raise ValueError("Changed start")
        runs.append(dict(plant_hz=hz,feedback_sha256=wall.digest(feedback),structural_sha256=wall.digest(beam),
                         sites=feedback["sites"],passes_all=feedback["passes_all"],failure=feedback["failure"],
                         clipped_commands=feedback["clipped_commands"],sample_count=len(beam["samples"]),
                         peak_requested_nm=max((abs(x) for cmd in feedback["commands"] for x in cmd["requested_nm"]),default=None),
                         max_elbow_residual_nm=beam["max_elbow_residual_nm"],max_deadline_discrepancy_m=beam["max_deadline_discrepancy_m"],
                         peaks=beam["peaks"]))
    return dict(**cell,origin="four_mm_structure_archive" if thickness==4 else "new_replay",runs=runs)


def metrics(cell,hz):
    if cell["runs"] is None:
        return None
    r, = (r for r in cell["runs"] if r["plant_hz"]==hz)
    if r["failure"] or any(s["error_m"] is None for s in r["sites"]):
        return None
    return dict(zip(METRICS,(r["sites"][1]["error_m"],r["sites"][2]["error_m"],r["peak_requested_nm"],
                             *(r["peaks"][k][k] for k in wall.refinement.METRICS)),strict=True))


def subtract(a,b):
    return None if a is None or b is None else {k:a[k]-b[k] for k in METRICS}


def interactions(cells):
    cells_by_key = {(c["forearm_delta_m"],c["policy"],c["wall_mm"]):c for c in cells}
    if len(cells_by_key)!=12 or len(cells)!=12:
        raise ValueError("Incomplete or duplicate factorial")
    results = []
    for hz in (400,800):
        for t in (3,2):
            effects = {}
            for delta,size in ((-.02,"short"),(.02,"long")):
                effects[size]={}
                for p in ("teacher","clone"):
                    effects[size][p]=subtract(metrics(cells_by_key[delta,p,t],hz),metrics(cells_by_key[delta,p,4],hz))
            policy = {s:subtract(e["clone"],e["teacher"]) for s,e in effects.items()}
            length = {p:subtract(effects["long"][p],effects["short"][p]) for p in ("teacher","clone")}
            results.append(dict(plant_hz=hz,wall_mm=t,wall_minus_4mm=effects,
                                clone_minus_teacher_wall_effect_by_length=policy,
                                long_minus_short_wall_effect_by_policy=length,
                                three_way_long_minus_short_policy_interaction=subtract(policy["long"],policy["short"])))
    return results


def study():
    load = wall.base.retime.policy.segments.load
    old = load(*SOURCE)
    structural = load(*wall.refinement.SOURCE)
    motion = load(*wall.structure.SOURCE)
    frozen = load(*wall.base.retime.SOURCE)
    designs = load(*wall.CATALOG)
    if any(old["sources"][k]!=v for k,v in (wall.CATALOG,wall.refinement.SOURCE,wall.structure.SOURCE,wall.base.retime.SOURCE)):
        raise ValueError("Wrong parent archive lineage")
    jobs=[]
    for c in structural["cases"]:
        route, = (r for r in frozen["records"] if r["record_id"]==c["record_id"] and r["task_id"]==old["task_id"] and r["split"]=="held_out")
        source, = (r for r in motion["cases"] if (r["record_id"],r["policy"])==(c["record_id"],c["policy"]))
        a, = (x for x in c["trials"] if x["multiplier"]==2)
        b, = (x for x in source["trials"] if x["multiplier"]==2)
        catalog, = (x for x in designs["cases"] if x["forearm_change_m"]==c["forearm_delta_m"])
        for d in catalog["walls"]:
            previous = None
            if (c["record_id"],c["policy"])==(old["record_id"],old["policy"]):
                if old["segment_s"]!=a["segment_s"] or old["reference_sha256"]!=c["reference_sha256"]:
                    raise ValueError("Unmatched prior wall study")
                previous, = (v for v in old["walls"] if v["wall_mm"]==d["wall_mm"])
            jobs.append((c,route,a,b,d,previous))
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(evaluate,*j) for j in jobs]
        cells = [f.result() for f in futures]
    return dict(schema="daedalus.cartesian_shelf_wall_factorial.v1",sources={**old["sources"],SOURCE[0]:SOURCE[1]},
                task_id=old["task_id"],split=old["split"],checkpoint_sha256=frozen["checkpoint_sha256"],
                teacher_sha256=frozen["teacher_sha256"],control_hz=40,kp=wall.base.fb.KP,kd=wall.base.fb.KD,
                phase=0,multiplier=2,payload_kg=0.,cells=cells,contrasts=interactions(cells),
                scope="Exploratory reuse of one synthetic shelf route. Wall comparisons hold knots and clock fixed within record. "
                      "Cross-record contrasts include each length and policy's own knots and registered duration. "
                      "Unloaded rigid tracking and one-way clamped beam samples. No allowable or continuous-time guarantee.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,allow_nan=False,indent=2))
