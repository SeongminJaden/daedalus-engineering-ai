"""Offline two-origin decision using complete observed preparation, hold and task evidence."""
import json
import math
from . import embodiment_arch_settled_origin_transfer as transfer

SHA = "ca3f1c91142fe0456543b38bf2f0f91459c852c47d918ca806d3dae9e70fe847"
ARCHIVE = transfer.ARCHIVE.with_name("embodiment-arch-two-origin-choice-v1.json")
COSTS = ("forearm_mass_kg","worst_requested_nm","worst_stress_pa","worst_completion_s")
PHYSICAL = ("stress_pa","displacement_m","stock","unclipped")
TASK = (*PHYSICAL,"completed","tracking")


def read_path(row,*keys):
    for key in keys:
        if not isinstance(row,dict):
            return None
        row=row.get(key)
    return row


def assess(task, case, motion, static_pass, protocol):
    reasons=[]
    measurements=[]
    def screen(label,run,keys,prep=False):
        flags=run.get("checks",{})
        reasons.extend(f"{label}.{key}" for key in keys if flags.get(key) is not True)
        metrics=run if prep else run.get("metrics",{})
        peaks=metrics.get("beam_peaks" if prep else "peaks")
        values={"requested_nm":metrics.get("peak_requested_nm"),"stress_pa":read_path(peaks,"stress_pa","stress_pa"),
                "displacement_m":read_path(peaks,"displacement_m","displacement_m"),"gap_mm":run.get("min_gap_mm")}
        bounds=protocol["limits"]
        for k,cap in (("requested_nm",bounds["torque_cap_nm"]),("stress_pa",bounds["stress_limit_pa"]),
                      ("displacement_m",bounds["displacement_limit_m"]),("gap_mm",None)):
            v=values[k]
            if type(v) not in (int,float) or not math.isfinite(v):
                reasons.append(f"{label}.missing_{k}")
                values[k]=None
            elif (v<=0 if cap is None else v>cap):
                reasons.append(f"{label}.{k}_limit")
        if not prep:
            error=metrics.get("error_m")
            if type(error) not in (float,int) or not math.isfinite(error) or not 0<=error<=bounds["goal_limit_m"]:
                reasons.append(f"{label}.goal_error")
            if metrics.get("clips")!=0 or "stop" not in metrics or metrics["stop"] is not None:
                reasons.append(f"{label}.clip_or_stop_evidence")
        measurements.append(dict(phase=label,trace_sha256=run.get("trace_sha256"),**values))
        if not run.get("trace_sha256"):
            reasons.append(f"{label}.missing_trace")
    if static_pass is not True:
        reasons.append("static_preparation")
    screen("preparation",motion or {},(*PHYSICAL,"deadline","travel"),True)
    screen("hold",case.get("hold") or {},(*TASK,"terminal_joint","terminal_speed"))
    if case.get("released") is not True:
        reasons.append("not_released")
    hold=case.get("hold") or {}
    for field,cap in (("terminal_joint_error_rad","joint_endpoint_limit_rad"),("terminal_speed_rad_s","terminal_speed_limit_rad_s")):
        value=case.get(field,hold.get(field))
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=protocol[cap]:
            reasons.append("hold."+field)
    rows=case.get("sites") or []
    sites=[]
    passed=0
    for i,goal in enumerate(task["xyz_m"][1:]):
        row=rows[i] if i<len(rows) else {}
        label=f"site_{i+1}"
        correct=(row.get("site")==i+1 and row.get("goal_m")==goal and row.get("deadline_s")==3.+i*.5)
        status=row.get("status","missing")
        sites.append(dict(site=i+1,status=status,observed=row.get("run") is not None))
        if not correct or status!="passed":
            reasons.append(f"{label}.{status}" if correct else f"{label}.missing_or_mismatched")
        if row.get("run") is not None:
            screen(label,row["run"],TASK)
            passed+=int(correct and status=="passed")
        elif status=="passed":
            reasons.append(f"{label}.missing_run")
    if len(rows)!=3 or case.get("sequence_pass") is not True:
        reasons.append("incomplete_sequence")
    return dict(task_id=task["task_id"],sites=sites,passed_goals=passed,measurements=measurements,
                eligible=not reasons,reasons=reasons,completion_s=None if reasons else rows[-1]["deadline_s"])


def decide(candidates):
    valid={k:v["costs"] for k,v in candidates.items() if v["eligible"] and
           all(type(v["costs"].get(c)) in (float,int) and math.isfinite(v["costs"][c]) for c in COSTS)}
    def dominates(a,b):
        return all(a[c]<=b[c] for c in COSTS) and any(a[c]<b[c] for c in COSTS)
    frontier=sorted(k for k,v in valid.items() if not any(dominates(w,v) for w in valid.values()))
    return dict(eligible=sorted(valid),frontier=frontier,selected=min(frontier,key=lambda k:(
        *(valid[k][c] for c in COSTS),k),default=None))


def audit():
    settled=transfer.settled
    pin=transfer.prior.source.pinned
    second=pin(transfer.ARCHIVE,SHA)
    first=pin(settled.ARCHIVE,transfer.SHA)
    prep=pin(settled.prep.ARCHIVE,settled.SHA)
    rest=settled.prep.task.rest
    commissioning=pin(rest.ARCHIVE,settled.prep.task.SHA)
    if (second["original_task"]!=first["task"] or second["task"]["task_id"]==first["task"]["task_id"]
        or any(x["task"]["split"]!="held_out" or x["task"]["family"]!="arch" for x in (first,second))
        or any(first[k]!=second[k] or first[k]!=prep[k] for k in ("limits","adapted_sha256","control_hz","plant_hz",
               "joint_endpoint_limit_rad","terminal_speed_limit_rad_s","kp","kd","payload_kg"))
        or second["sources"][settled.ARCHIVE.name]!=transfer.SHA or first["sources"][settled.prep.ARCHIVE.name]!=settled.SHA
        or second["sources"][rest.ARCHIVE.name]!=settled.prep.task.SHA):
        raise ValueError("Unmatched origins or policy/control protocol")
    candidates={}
    for name in ("short","nominal"):
        a,b=first["cases"][name],second["cases"][name]
        initial=commissioning["cases"][name]
        static=initial["options"][initial["selected"]]
        motion,=[r for r in prep["cases"][name]["runs"] if r["ticks"]==64]
        design=b["properties"]["design_sha256"]
        if (transfer.prior.source.bc._digest(a)!=second["original_control"][name]["case_sha256"]
            or design!=a["design_sha256"] or design!=prep["cases"][name]["design_sha256"]
            or initial["selected"]!="40x80x3.5/folded" or initial["design_sha256"]["40x80x3.5"]!=design
            or static["mass_kg"]!=b["properties"]["beam"]["mass_kg"] or static["start_rad"]!=b["folded_start_rad"]):
            raise ValueError("Incompatible executed design or duplicate control")
        origins=[assess(first["task"],a,motion,static["summary"]["sampled_pass"],first),
                 assess(second["task"],b,b.get("motion"),read_path(b,"static_path","summary","sampled_pass"),second)]
        measured=[m for o in origins for m in o["measurements"]]
        eligible=all(o["eligible"] for o in origins)
        costs=dict(forearm_mass_kg=static["mass_kg"],worst_completion_s=max(o["completion_s"] for o in origins) if eligible else None)
        for cost,metric in (("worst_requested_nm","requested_nm"),("worst_stress_pa","stress_pa")):
            costs[cost]=max((m[metric] for m in measured if m[metric] is not None),default=None)
        candidates[name]=dict(design_sha256=design,eligible=eligible,costs=costs,origins=origins,
                              completed_goals=sum(o["passed_goals"] for o in origins),required_goals=6)
    return dict(schema="daedalus.arch_two_origin_choice.v1",sources={transfer.ARCHIVE.name:SHA,
                settled.ARCHIVE.name:transfer.SHA,settled.prep.ARCHIVE.name:settled.SHA,rest.ARCHIVE.name:settled.prep.task.SHA},
                task_groups=[first["task"],second["task"]],candidates=candidates,decision=decide(candidates),
                cost_order=COSTS,**{k:first[k] for k in ("limits","adapted_sha256","payload_kg","kp","kd","control_hz","plant_hz",
                                                        "joint_endpoint_limit_rad","terminal_speed_limit_rad_s")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
