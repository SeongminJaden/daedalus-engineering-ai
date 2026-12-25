"""Screen two fixed walls over commissioned arch-01 and vertical-02 under explicit caps."""
import argparse
import hashlib
import json

from . import embodiment_radial_vertical_wall_route_choice as route

PINS = {
    "radial-arch-wall-commissioning":"4e0c5b1bce417560af670cf8821b36f59424e0f69801d72bfed0e50564f7d387",
    "radial-vertical-wall-commissioning":"8de9d8934fc7d532d30bd4dd1c592e36bec57a8947b85c34897b883370f5426b",
    "arch-settled-handoff":"20a6abc2b3a56a9b7f97b9b50a7c777fa7efc4b88ff404cbed4e33fb3fe1018c",
    "arch-commissioning-dynamics":"1ecf80d5b7a9a1b46adbb4624447699d0af74cb783db78922d918086fb0bad5c",
    "radial-arch-execution":"2d0bc0551cb2a6c36594a530a388ab88a611d0af58a342ba76b13527a29e371b",
    "radial-arch-wall-transfer":"522ed7ca16cd9055bc0430a94b0cbc2a719e81e21464b9006fb478e65547ee48",
    "radial-vertical-placement-two-third-retiming":route.PINS["placement-two-third-retiming"],
    "radial-vertical-wall-prefix":route.PINS["wall-prefix"],
    "radial-two-origin-choice":"0102e6dc610801c688830835b738fce769497bb07b52a2157b587ddeb6e65839",
}
TASKS=("arch","vertical_approach")
STATE=("q_rad","qd_rad_s","reference_q_rad")


def phases(move, hold, task_runs, deadline, site_status):
    prep_gates=("deadline","unclipped","travel","stock","stress_pa","displacement_m")
    state=move["terminal"]
    if any(hold["start"][k]!=state[k] for k in STATE):
        raise ValueError("Preparation handoff mismatch")
    records=[dict(phase="commissioning_motion",torque_nm=move["peak_requested_nm"],stress_pa=move["beam_peaks"]["stress_pa"]["stress_pa"],
                  trace=move["trace_sha256"],checks={k:move["checks"][k] for k in prep_gates})]
    for label,run,open_tracking in [("commissioning_hold",hold,False),*task_runs]:
        if any(run["start"][k]!=state[k] for k in STATE):
            raise ValueError("Discontinuous phase handoff")
        checks=dict(run["checks"])
        if open_tracking:
            del checks["tracking"]
        records.append(dict(phase=label,torque_nm=run["metrics"]["peak_requested_nm"],
                            stress_pa=run["metrics"]["peaks"]["stress_pa"]["stress_pa"],trace=run["trace_sha256"],checks=checks))
        state=run["terminal"]
    return dict(completion_s=deadline,site_status=site_status,phases=records)


def observations(d):
    a,v,h,p,r,t,failed,vertical_prefix,origins=(d[k] for k in PINS)
    thin,thick=t["baseline_properties"],t["candidate_properties"]
    model=t["model_sha256"]
    motion,=[s for s in p["cases"]["short"]["runs"] if s["ticks"]==64]
    hold=h["cases"]["short"]["hold"]
    if (origins["model_sha256"]!=model or origins["candidates"]["short"]["design_sha256"]!=thin["design_sha256"]
            or origins["task_groups"][0]!=a["task"] or not origins["candidates"]["short"]["origins"][0]["eligible"]
            or not v["static_checks"]["sampled_pass"] or len(a["static_samples"])!=17
            or not all(all(x is True for x in s["checks"].values()) for s in a["static_samples"])
            or any(s["hold_joint_limit_rad"]!=p["joint_endpoint_limit_rad"] or s["hold_speed_limit_rad_s"]!=p["terminal_speed_limit_rad_s"] for s in (a,v))
            or a["candidate_properties"]!=thick or v["properties"]!=thick or vertical_prefix["properties"]!=thick
            or not all(s["design_sha256"]==thin["design_sha256"] for s in (r,p["cases"]["short"],h["cases"]["short"],failed))
            or any(x!=model for x in (a["model_sha256"],v["model_sha256"],failed["model_sha256"],vertical_prefix["model_sha256"]))
            or any(x["task"]!=a["task"] for x in (p,h,r,t)) or v["task"]!=failed["task"] or v["task"]!=vertical_prefix["task"]
            or any(x["task"]["split"]!="held_out" for x in (a,v)) or a["task"]["family"]!="arch"
            or v["task"]["demo_id"]!="vertical_approach-02" or not h["cases"]["short"]["released"]
            or p["cases"]["short"]["start_q_rad"]!=a["initial_rest_rad"] or a["initial_rest_rad"]!=v["initial_rest_rad"]
            or motion["reference_sha256"]!=a["movement"]["reference_sha256"] or hold["terminal"]!=r["handoff"]
            or not all(x["route_pass"] for x in (a,v)) or v["achieved_handoff"] is None
            or a["block_reason"] or v["commissioning_block_reason"]
            or any(a[k]!=s[k] for s in (p,h,r,t,vertical_prefix) for k in ("kp","kd","control_hz","plant_hz","payload_kg","limits"))
            or v["limits"]!=a["limits"] or any(x["model_sha256"]!=model for x in [row["request"] for row in r["radial"]])
            or a["target_q_rad"]!=p["cases"]["short"]["target_q_rad"]
            or v["preparation_target_rad"]!=vertical_prefix["prescribed_start"]["q_rad"]
            or v["sources"][ "embodiment-radial-vertical-wall-prefix-v1.json"]!=PINS["radial-vertical-wall-prefix"]):
        raise ValueError("Mismatched commissioned design, task, handoff or policy")
    def arch_case(motion,hold,rows):
        if [s["goal_m"] for s in rows]!=a["task"]["xyz_m"][1:] or [s["deadline_s"] for s in rows]!=[3,3.5,4]:
            raise ValueError("Arch schedule mismatch")
        return phases(motion,hold,[(f"site{j['site']}",j["run"],False) for j in rows],4.,[s["status"] for s in rows])
    task_runs=[]
    if [s["periods_ticks"] for s in v["sites"]]!=[[40],[40],[48],[56,16],[40],[40]]:
        raise ValueError("Vertical schedule mismatch")
    for s in v["sites"]:
        task_runs.append((f"site{s['site']}_movement",s["movement"],s["site"]==4))
        if s["hold"] is not None:
            task_runs.append((f"site{s['site']}_hold",s["hold"],False))
    return {"3.5":dict(properties=thin,arch=arch_case(motion,hold,r["radial"]),vertical_approach=None),
            "4.0":dict(properties=thick,arch=arch_case(a["movement"],a["hold"],a["sites"]),
                       vertical_approach=phases(v["movement"],v["hold"],task_runs,v["sites"][-1]["scheduled_deadline_s"],
                                                [s["status"] for s in v["sites"]]))}


def decide(cases, caps):
    if set(caps)!={"mass_kg","stress_pa","torque_nm","arch_s","vertical_approach_s"} or any(
            x is not None and not route.entry.numeric(x) for x in caps.values()):
        raise ValueError("Invalid scenario caps")
    result={}
    for wall,case in cases.items():
        mass=case["properties"]["beam"]["mass_kg"]
        failures=["forearm_mass"] if caps["mass_kg"] is not None and mass>caps["mass_kg"] else []
        unknown=[k for k,v in caps.items() if v is None]
        tasks={}
        for task in TASKS:
            obs=case[task]
            if obs is None:
                unknown.append(task+":missing_commissioned_route")
                tasks[task]=None
                continue
            expected_count = 3 if task=="arch" else 6
            if len(obs["site_status"]) != expected_count or len(obs["phases"]) != (5 if task=="arch" else 9):
                unknown.append(task+":missing_phase_or_site")
            if any(s!="passed" for s in obs["site_status"]):
                failures.append(task+":site_failed")
            deadline=caps[task+"_s"]
            if not route.entry.numeric(obs.get("completion_s")):
                unknown.append(task+":missing_completion_time")
            elif deadline is not None and obs["completion_s"]>deadline:
                failures.append(task+":deadline")
            peaks={}
            for key in ("stress_pa","torque_nm"):
                valid=[p for p in obs["phases"] if route.entry.numeric(p.get(key))]
                if len(valid)!=len(obs["phases"]) or not valid:
                    unknown.append(task+":missing_"+key)
                peak=max(valid,key=lambda p:p[key]) if valid else None
                peaks[key]=dict(value=peak[key],phase=peak["phase"],trace_sha256=peak["trace"]) if peak else None
                if peak and caps[key] is not None and peak[key]>caps[key]:
                    failures.append(task+":"+key)
            for phase in obs["phases"]:
                required={"completed","stock","stress_pa","displacement_m","tracking","unclipped"}
                if phase["phase"]=="commissioning_motion":
                    required={"deadline","unclipped","travel","stock","stress_pa","displacement_m"}
                elif phase["phase"]=="commissioning_hold":
                    required.update(("terminal_joint","terminal_speed"))
                elif task=="vertical_approach":
                    required.add("travel")
                    if phase["phase"]=="site4_movement":
                        required.remove("tracking")
                unknown.extend(f"{task}:{phase['phase']}:missing_{g}" for g in sorted(required-phase["checks"].keys()))
                for gate,val in phase["checks"].items():
                    if val is False:
                        failures.append(f"{task}:{phase['phase']}:{gate}")
                    elif val is not True:
                        unknown.append(f"{task}:{phase['phase']}:{gate}")
            tasks[task]=dict(completion_s=obs["completion_s"],site_status=obs["site_status"],observed_peaks=peaks)
        result[wall]=dict(design_sha256=case["properties"]["design_sha256"],mass_kg=mass,tasks=tasks,
                          failures=failures,unknown=unknown,status="infeasible" if failures else "unknown" if unknown else "eligible")
    return result


def audit(mass_kg=None,stress_pa=None,torque_nm=None,arch_s=None,vertical_approach_s=None):
    caps=dict(mass_kg=mass_kg,stress_pa=stress_pa,torque_nm=torque_nm,arch_s=arch_s,vertical_approach_s=vertical_approach_s)
    docs={}
    for name,sha in PINS.items():
        raw=route.entry.SOURCE.with_name(f"embodiment-{name}-v1.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError("Commissioning source hash mismatch")
        docs[name]=json.loads(raw)
    result=decide(observations(docs),caps)
    failed=docs["radial-vertical-placement-two-third-retiming"]
    return dict(schema="daedalus.radial_commissioned_choice.v1",sources=PINS,caps=caps,candidates=result,
                model_sha256=docs["radial-arch-wall-commissioning"]["model_sha256"],
                tasks=[docs[k]["task"] for k in ("radial-arch-wall-commissioning","radial-vertical-wall-commissioning")],
                excluded_prescribed_3_5mm_vertical_control=dict(leg=3,checks=failed["run"]["checks"],
                    trace_sha256=failed["run"]["trace_sha256"],successors=failed["successors"]),
                eligible_wall_mm=[w for w,c in result.items() if c["status"]=="eligible"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("mass_kg","stress_pa","torque_nm","arch_s","vertical_approach_s"):
        parser.add_argument("--"+key.replace("_","-"),type=float)
    print(json.dumps(audit(**vars(parser.parse_args())),sort_keys=True,separators=(",",":"),allow_nan=False))
