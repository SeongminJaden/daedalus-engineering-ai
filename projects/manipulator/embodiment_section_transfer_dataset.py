"""Export authenticated design/episode pairs for the spacer, manifold and shim-carrier fixtures."""
import json
from pathlib import Path

from . import embodiment_shim_carrier_transfer as shim
from .embodiment_triangular_paired_dataset import encoded

geometry = shim.geometry
digest = shim.source.digest
phase = shim.design.prior.phase
ARCHIVE = shim.ARCHIVE.with_name("embodiment-section-transfer-dataset-v1.json")
SCHEMA = "daedalus.embodiment.section_transfer_dataset.v1"
PINS = {
    geometry.ARCHIVE.name: shim.GEOMETRY_SHA,
    shim.payload_trial.ARCHIVE.name: shim.HEAVY_SHA,
    shim.manifold.ARCHIVE.name: shim.schedule.MANIFOLD_SHA,
    shim.ARCHIVE.name: "a4faaf8d0c2e8f7202e1bf5382906f6f40833339f7b641700abc947a26436526",
}
ROLES = {"spacer": "design_selection", "manifold": "retrospective_transfer",
         "shim_carrier": "prospective_transfer"}


def export():
    redesign, spacer, manifold, new = [
        shim.source.radial.previous.pinned(ARCHIVE.with_name(name), sha) for name, sha in PINS.items()]
    shim.verify_choice(redesign)
    receipt = new["receipt"]
    policy = redesign["policy_sha256"]
    if (digest(receipt["body"]) != receipt["sha256"] or receipt["body"]["geometry_study_sha256"] != shim.GEOMETRY_SHA
            or receipt["body"]["decision_sha256"] != redesign["decision"]["sha256"]
            or any(p != policy for p in [spacer["policy_sha256"], manifold["policy_sha256"], receipt["body"]["policy_sha256"]])):
        raise ValueError("Changed frozen decision or policy lineage")
    goals = {"spacer": spacer["goals_mm"], "manifold": manifold["goals_mm"], "shim_carrier": receipt["body"]["goals_mm"]}
    tasks = {k:dict(role=ROLES[k], goals_mm=v, task_id=digest([SCHEMA,k,v]), frame="base",
                    ordered_ticks=[16,16]) for k,v in goals.items()}
    equipment, episodes, seen = {}, [], set()
    inputs = {
        ("spacer","4.0"): (spacer,shim.payload_trial.ARCHIVE.name,"/outcomes/4.0/legs"),
        ("spacer","4.1"): (redesign,geometry.ARCHIVE.name,"/development_legs"),
        ("manifold","4.0"): (manifold,shim.manifold.ARCHIVE.name,"/outcomes/4.0/legs"),
        ("manifold","4.1"): (redesign,geometry.ARCHIVE.name,"/evaluation/legs"),
        ("shim_carrier","4.1"): (new,shim.ARCHIVE.name,"/legs"),
    }
    for wall,option in redesign["development_options"].items():
        prep = spacer["outcomes"]["4.0"] if wall=="4.0" else redesign["commissioning_runs"]
        release = spacer["outcomes"]["4.0"]["release"] if wall=="4.0" else redesign["release"]
        prep_rows = {}
        state = redesign["folded_start"]
        for name,ticks,gates in [("movement",64,shim.design.prior.MOTION),("hold",16,shim.design.prior.HOLD)]:
            prep_rows[name],state=phase(prep[name],state,ticks,gates)
        if state != release or (wall=="4.1" and digest(state)!=receipt["body"]["release_sha256"]):
            raise ValueError("Invalid commissioning handoff")
        equipment[wall] = dict(design_sha256=option["design_sha256"],forearm_plus_drive_mass_kg=option["mass_kg"],
            release_sha256=digest(state),folded_start_sha256=digest(redesign["folded_start"]),commissioning=prep_rows,
            source=shim.payload_trial.ARCHIVE.name if wall=="4.0" else geometry.ARCHIVE.name,
            source_pointer="/outcomes/4.0" if wall=="4.0" else "/commissioning_runs")
        for fixture,task in tasks.items():
            key=digest([SCHEMA,task["task_id"],option["design_sha256"],policy,digest(state)])
            row=dict(episode_id=key,fixture=fixture,role=task["role"],wall_mm=wall,task_id=task["task_id"],
                     commissioning_ref=wall,required_marks=2,marks=None,outcome=None,status="unassessed",
                     source=None,source_pointer=None)
            episodes.append(row)
            if (fixture,wall) not in inputs:
                continue
            doc,name,pointer=inputs[fixture,wall]
            legs=doc
            for token in pointer.strip("/").split("/"):
                legs=legs[token]
            marks=[]
            before=release
            measures=dict(prep_rows)
            for i,(leg,xyz) in enumerate(zip(legs,task["goals_mm"],strict=True)):
                if leg["start"]!=before or leg["goal_m"]!=[x/1000 for x in xyz]:
                    raise ValueError("Invalid task or achieved-state continuity")
                run=leg["run"]
                metric,after=phase(run,before,16,shim.design.prior.MARK)
                trace=run["trace_sha256"] if run else None
                if run and (trace in seen or leg["status"]!=metric["status"]):
                    raise ValueError("Repeated trace or inconsistent gate")
                if run:
                    seen.add(trace)
                measures[f"mark_{i+1}"]=dict(metric,status=leg["status"])
                marks.append(dict(index=i,source_pointer=f"{pointer}/{i}",status=leg["status"],
                    request=leg.get("request"),policy=leg["policy"],gates=leg["gates"],metrics=metric["metrics"],
                    start_sha256=digest(before) if before is not None else None,
                    trace_sha256=trace,stock_sha256=run["stock_sha256"] if run else None))
                before=after
            sc=shim.design.prior.select({wall:dict(mass_kg=option["mass_kg"],loads={"200":measures})},
                                        [200],geometry.CAPS)["scores"][wall]
            if fixture=="spacer":
                ref=redesign["decision"]["body"]["scores"][wall]
            elif fixture=="shim_carrier":
                ref=new["score"]
            elif wall=="4.1":
                ref=redesign["evaluation"]["score"]
            else:
                ref=redesign["evaluation"]["baseline_4mm"]
            if sc["status"]!=ref["status"] or sc["observed_peaks"]!=ref["observed_peaks"]:
                raise ValueError("Independent episode score differs from source")
            row.update(source=name,source_pointer=pointer,marks=marks,outcome=sc,status=sc["status"])
    return dict(schema=SCHEMA,sources=PINS,policy_sha256=policy,development_receipt_sha256=redesign["decision"]["sha256"],
                frozen_choice="4.1",payload_kg=.2,controller_hz=32,plant_hz=256,limits=spacer["limits"],
                selection_caps=geometry.CAPS, mass_limit_kg=geometry.MASS_LIMIT_KG, tasks=tasks,designs=equipment,
                episodes=episodes,usage="Synthetic paired design evaluation; training is outside this export.")


def read_split(path, role):
    if role not in ROLES.values():
        raise ValueError("Unregistered split role")
    raw=Path(path).read_bytes()
    if raw != encoded(export()).encode():
        raise ValueError("Evidence differs from canonical source reconstruction")
    data=json.loads(raw)
    return [row for row in data["episodes"] if row["role"]==role]


if __name__=="__main__":
    print(encoded(export()),end="")
