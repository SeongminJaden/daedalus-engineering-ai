"""Offline drive selection requiring complete independently commissioned 125/150 g connector scenarios."""
import argparse
import json
import math

from . import embodiment_connector_loaded_commission as loaded

source = loaded.source
parent = loaded.parent
choice = loaded.choice
BASE = parent.ARCHIVE
HEAVY = loaded.ARCHIVE
PINS = {BASE.name:loaded.payload.SHA,
        HEAVY.name:"e6fefc8134eeb6bcc4799e10e97531e064109a77b2a57fb4460a961a1a260fcd",
        loaded.edge.prior.PARENT:loaded.edge.prior.SHA,choice.PARENT:choice.SHA}
ARCHIVE = BASE.with_name("embodiment-connector-robust-choice-v1.json")
LIMITS = dict(mass_kg=1.30,torque_nm=4.,stress_pa=100000.,displacement_m=5e-7,task_error_m=.001,deadline_s=.5)
OBJECTIVES = ("mass_kg","torque_nm","task_error_m")
PAYLOADS = ("125g","150g")


def observed(value):
    return type(value) in (float,int) and math.isfinite(value) and value>=0


def collect(part,payload,mass,episode,tasks):
    readings = {k:[] for k in LIMITS}
    readings["mass_kg"].append(("forearm_plus_drive",mass))
    failures,missing = [],[]
    ran = 0
    for phase in ("movement","hold",*parent.GOALS):
        task = phase in parent.GOALS
        status,run = tasks.get(phase,(None,None)) if task else (None,episode.get(phase))
        if task and status not in (None,"passed","unknown"):
            failures.append([phase,status])
        if run is None:
            missing.append([phase,"run"])
            continue
        if source.digest(run["trace"])!=run["trace_sha256"]:
            raise ValueError("Changed motion trace")
        gates = loaded.commission.MOTION_GATES if phase=="movement" else (
            ("completed","unclipped","stock","stress_pa","displacement_m","tracking","terminal_joint","terminal_speed")
            if phase=="hold" else ("completed","unclipped","stock","stress_pa","displacement_m","tracking"))
        for k in gates:
            value = run["checks"].get(k)
            if value is False:
                failures.append([phase,k])
            elif value is not True:
                missing.append([phase,k])
        for k,field in (("torque_nm","peak_requested_nm"),("stress_pa","stress_pa"),("displacement_m","displacement_m")):
            readings[k].append((phase,run.get(field)))
        if task:
            if status is None or status=="unknown":
                missing.append([phase,"status"])
            ran += status=="passed" and all(run["checks"].get(k) is True for k in gates)
            readings["task_error_m"].append((phase,run.get("terminal_error_m")))
            readings["deadline_s"].append((phase,run["trace"][-1]["tick"]/32 if run["checks"].get("completed") else None))
    peaks = {}
    for metric,samples in readings.items():
        missing.extend([phase,metric] for phase,v in samples if not observed(v))
        available = [(phase,v) for phase,v in samples if observed(v)]
        if available:
            phase,v = max(available,key=lambda item:item[1])
            peaks[metric] = dict(value=v,phase=phase,payload=payload)
    return dict(part=part,source_passes=ran,required=3,failures=failures,missing=missing,observed_peaks=peaks)


def decision(evidence,required,limits):
    if set(limits)!=set(LIMITS) or any(v is not None and not observed(v) for v in limits.values()):
        raise ValueError("Invalid limits")
    if not required or len(set(required))!=len(required) or any(k not in PAYLOADS for k in required):
        raise ValueError("Invalid scenario roster")
    rows = {}
    for part in (choice.AK10,choice.AK80):
        failures,missing,peaks = [],[],{}
        for payload in required:
            r = evidence.get(payload,{}).get(part)
            if r is None:
                missing.append([payload,"absent_scenario"])
                continue
            failures.extend([[payload,*x] for x in r["failures"]])
            missing.extend([[payload,*x] for x in r["missing"]])
            if r["source_passes"]!=r["required"] and not r["failures"] and not r["missing"]:
                missing.append([payload,"coverage"])
            for k,cap in limits.items():
                w = r["observed_peaks"].get(k)
                if not w or cap is None:
                    missing.append([payload,k])
                if w:
                    if k not in peaks or w["value"]>peaks[k]["value"]:
                        peaks[k]=w
                    if cap is not None and w["value"]>cap:
                        failures.append([payload,w["phase"],k])
        status = "ineligible" if failures else "unknown" if missing else "eligible"
        rows[part] = dict(status=status,failures=failures,missing=missing,observed_peaks=peaks)
    eligible = {p:r["observed_peaks"] for p,r in rows.items() if r["status"]=="eligible"}
    def dominates(x,y):
        return all(x[k]["value"]<=y[k]["value"] for k in OBJECTIVES) and any(x[k]["value"]<y[k]["value"] for k in OBJECTIVES)
    return dict(required_payloads=list(required),rows=rows,eligible=sorted(eligible),
                frontier=sorted(p for p,r in eligible.items() if not any(dominates(s,r) for s in eligible.values())))


def audit(limits=None):
    caps = LIMITS if limits is None else limits
    a,b,light,heavy = [source.radial.previous.pinned(BASE.with_name(n),sha) for n,sha in PINS.items()]
    if (a["goals_m"]!=b["goals_m"] or a["goals_m"]!=parent.GOALS or a["policy_sha256"]!=b["policy_sha256"]
            or a["teacher_sha256"]!=b["teacher_sha256"] or a["design_sha256"]!=b["design_sha256"] or a["limits"]!=b["limits"]
            or (a["payload_kg"],b["payload_kg"])!=(.125,.15) or (a["control_hz"],b["control_hz"],a["plant_hz"],b["plant_hz"])!=(32,32,256,256)
            or a["deadline_from_release_s"]!=b["task_ticks"]/32 or b["commissioning_ticks"]!=[64,16]
            or b["sources"].get(BASE.name)!=PINS[BASE.name] or light["control_source"]!={choice.PARENT:choice.SHA}):
        raise ValueError("Unmatched design, task, policy, timing or commissioning")
    evidence = {k:{} for k in PAYLOADS}
    for part,ep in ((choice.AK10,light["candidate"]),(choice.AK80,heavy)):
        c = a["cases"][part]
        state = loaded.edge.prior.release_state(ep,light["rows"][part]["phase_trace_sha256"])
        e = b["cases"][part]
        if state!=c["start"] or c["start_sha256"]!=e["conditional_start_sha256"]:
            raise ValueError("Wrong commissioning lineage")
        low_tasks,high_tasks = {},{}
        for site in parent.GOALS:
            label = c["sites"][site]["modes"]["supervisor"]
            key = label["execution_sha256"]
            run = c["executions"].get(key)
            if run and (source.digest(run)!=key or any(run["trace"][0][k]!=state[k] for k in loaded.commission.STATE)):
                raise ValueError("Unmatched 125 g execution")
            low_tasks[site] = label["status"],run
            target = e["sites"][site]["task"]
            run = target["run"]
            if run and (not e["release"] or source.digest(e["release"])!=e["release_sha256"] or
                        any(run["trace"][0][k]!=e["release"][k] or e["release"][k]!=e["hold"]["trace"][-1][k] for k in loaded.commission.STATE)):
                raise ValueError("Unmatched 150 g execution")
            high_tasks[site] = target["status"],run
        mass = light["rows"][part]["combined_mass_kg"]
        for name,episode,tasks in ((PAYLOADS[0],ep,low_tasks),(PAYLOADS[1],e,high_tasks)):
            evidence[name][part] = collect(part,name,mass,episode,tasks)
    compare = lambda l: {**{k:decision(evidence,[k],l) for k in PAYLOADS},"joint":decision(evidence,PAYLOADS,l)}
    return dict(schema="daedalus.connector_robust_choice.v1",sources=PINS,design_sha256=a["design_sha256"],policy_sha256=a["policy_sha256"],
                teacher_sha256=a["teacher_sha256"],goals_m=a["goals_m"],evaluation_use="reused_two_scenario_selection",
                objectives=list(OBJECTIVES),limits=caps,evidence=evidence,decisions=compare(caps),installed_choice=None)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limits-json",help="Complete JSON object in SI units, null marks an unknown limit")
    args=parser.parse_args()
    print(json.dumps(audit(json.loads(args.limits_json) if args.limits_json else None),sort_keys=True,separators=(",",":"),allow_nan=False))
