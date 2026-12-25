"""Conditional lateral-target replays at four illustrative inward-wall tolerance endpoints."""
import json

from core.assembly import forward_kinematics
from . import embodiment_radial_lateral_adaptation as adapted
from . import embodiment_lateral_policy_design_choice as choice
from . import embodiment_arch_preparation_sections as sections

source=adapted.source
WIDTHS={"3.5":(3.4,3.6),"4.0":(3.9,4.1)}
CAPS=dict(mass_kg=.36,error_m=.001,stress_pa=100000.,torque_nm=4.)


def metrics(props,run):
    return dict(mass_kg=props["beam"]["mass_kg"],error_m=run["metrics"]["error_m"],
                stress_pa=run["metrics"]["peaks"]["stress_pa"]["stress_pa"],torque_nm=run["metrics"]["peak_requested_nm"])


def screen(rows,caps):
    if set(caps)!=set(CAPS) or any(v is not None and not choice.entry.numeric(v) for v in caps.values()):
        raise ValueError("Invalid supplied limits")
    if not rows or len({r["wall_mm"] for r in rows}) != len(rows):
        raise ValueError("Expected distinct nonempty wall samples")
    failed=[]
    missing=[]
    for r in rows:
        if r["status"] is None:
            missing.append([r["wall_mm"],"execution_status"])
        elif r["status"] != "passed":
            failed.append([r["wall_mm"],r["status"]])
        for k in CAPS:
            value=r["metrics"].get(k)
            if value is None or caps[k] is None:
                missing.append([r["wall_mm"],k])
            elif not choice.entry.numeric(value):
                raise ValueError("Invalid demand")
            elif value>caps[k]:
                failed.append([r["wall_mm"],k])
    return dict(status="ineligible" if failed else "unknown" if missing else "eligible",violations=failed,missing=missing)


def audit():
    pin=source.radial.previous.pinned
    src=pin(source.ARCHIVE.with_name("embodiment-radial-lateral-adaptation-v1.json"),choice.PINS["radial-lateral-adaptation"])
    seam=pin(source.ARCHIVE.with_name("embodiment-radial-seam-gauge-v1.json"),adapted.SEAM_SHA)
    base=pin(source.radial.ARCHIVE,source.RADIAL_SHA)["model"]
    model=src["adapted_model"]
    if (source.digest(model)!=src["adapted_model_sha256"] or source.digest(base)!=model["base_sha256"]
            or src["heldout_task"]!=adapted.HELDOUT or set(src["evaluation"])!=set(WIDTHS)):
        raise ValueError("Changed policy or task")
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases={}
    for width,offsets in WIDTHS.items():
        old=src["evaluation"][width]
        state=seam["cases"][width]["start"]
        control=old["sites"][0]["adapted"]
        nominal=source.transfer.wall.section_arm(donor,(40,80,float(width)))
        props=source.transfer.wall.properties(nominal)
        if (source.digest(state)!=old["start_sha256"] or props["design_sha256"]!=old["design_sha256"]
                or old["hold_trace_sha256"]!=seam["cases"][width]["hold_trace_sha256"] or control["status"]!="passed"):
            raise ValueError("Unpaired nominal source")
        rows=[dict(wall_mm=float(width),status="passed",properties=props,metrics=metrics(props,control["run"]),
                   run_sha256=control["run"]["trace_sha256"],reused_nominal=True)]
        for w in offsets:
            arm=source.transfer.wall.section_arm(donor,(40,80,w))
            props=source.transfer.wall.properties(arm)
            tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            decisions=[]
            for index,goal in enumerate(src["heldout_task"]["independent_sites_m"]):
                pair=old["sites"][index]
                d=adapted.infer(base,model,tool,goal)
                if (tool!=pair["adapted"]["request"]["tool_xyz"] or d!=pair["adapted"]["decision"]
                        or source.radial.predict(base,tool,goal)!=pair["baseline"]["decision"]):
                    raise ValueError("Changed paired observation or action")
                decisions.append(d)
            static,=sections.evaluate(arm,props,[dict(index=0,q_rad=state["q_rad"])],src)
            row=dict(wall_mm=w,properties=props,transferred_start_sha256=old["start_sha256"],commissioning=None,
                     static_start=static,decisions=decisions,run=None,status="static_start_failed",metrics=dict(mass_kg=props["beam"]["mass_kg"]))
            if all(v is True for v in static["checks"].values()):
                run,=source.execute(arm,source.settled.physics.schedule.stock_evaluator(arm),src["heldout_task"]["independent_sites_m"][:1],
                                    state,src["limits"],lambda t,g:adapted.infer(base,model,t,g),src["adapted_model_sha256"])
                row.update(run=run,status=run["status"])
                if run["run"] is not None:
                    if run["run"]["references_sha256"]!=control["run"]["references_sha256"] or run["decision"]!=control["decision"]:
                        raise ValueError("Changed matched reference")
                    row["metrics"]=metrics(props,run["run"])
            rows.append(row)
        rows.sort(key=lambda r:r["wall_mm"])
        scenarios={name:screen(rows,caps) for name,caps in (
            ("source",CAPS),("stress_85kPa",dict(CAPS,stress_pa=85000.)),
            ("torque_3.6Nm",dict(CAPS,torque_nm=3.6)),("both_tight",dict(CAPS,stress_pa=85000.,torque_nm=3.6)))}
        cases[width]=dict(start=state,nominal_design_sha256=old["design_sha256"],rows=rows,scenarios=scenarios,
                          continuous_interval_eligibility=None)
    return dict(schema="daedalus.lateral_wall_tolerance.v1",sources=choice.PINS|{source.radial.ARCHIVE.name:source.RADIAL_SHA},
                model_sha256=src["adapted_model_sha256"],task=src["heldout_task"],cases=cases,illustrative_deviation_mm=.10,
                scope="Conditional replays at two endpoints and archived nominal per wall; untested interior geometries unassessed")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
