"""Export three observed synthetic shelf design/control episodes without running a simulator."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]/"docs"/"physical_ai"
ARCHIVE = ROOT/"embodiment-shelf-paired-episodes-v1.json"
PINS = {
    "arch-choice-shelf-validation":"7c5c88ac5694c61749a59bf2148084856405df9d31cbc1cd88463879ef58fbad",
    "shelf-teacher-retime":"450c88cbac98e319959e138231c303d9c6f9301de45aad03fe84aa64f879cdda",
    "shelf-teacher-hold":"825a6ac1f044e33288d38da2e2e1442d852ff3b36d93a65421e74b7a08a6babb",
    "shelf-teacher-full-prefix":"1ca85cde01ca5e0b242a993464679796ada5b0a6c87534aaebb00af06f9c3184",
    "shelf-teacher-slow-prefix":"cc2acaf7a64843cb84522b51f9ac5b812c31f9b2e206076cffb906c0c68edb24"}
PHASES=("preparation","preparation_hold","first_move","first_hold","second_move")


def encode(data):
    return json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(encode(data)).hexdigest()


def load(root):
    sources={}
    manifest={}
    for label,sha in PINS.items():
        name=f"embodiment-{label}-v1.json"
        raw=(root/name).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError(f"Changed source: {name}")
        sources[label]=json.loads(raw)
        manifest[name]=sha
    for doc in sources.values():
        for name,sha in doc["sources"].items():
            if name not in manifest:
                raw=(root/name).read_bytes()
                manifest[name]=hashlib.sha256(raw).hexdigest()
            if manifest[name]!=sha:
                raise ValueError(f"Inconsistent parent: {name}")
    return sources,manifest


def phase(name,run,site,start_tick,ticks,source_label):
    row=dict(phase=name,start_tick=start_tick,deadline_tick=start_tick+ticks,source_sha256=PINS[source_label],
             outcome="blocked" if run is None else "observed",execution_sha256=None,action=None,labels=None)
    if site and site.get("request"):
        row["action"]={k:site[k] for k in ("request","decision","command_source","command_m")}
    if run is None:
        return row
    code=run.get("trace_sha256") or digest(run["trace"])
    motion=name=="preparation"
    m=run if motion else run["metrics"]
    peaks=m["beam_peaks"] if motion else m["peaks"]
    end=run.get("terminal") or run["trace"][-1]
    row.update(execution_sha256=code,labels=dict(checks=run["checks"],error_m=end["task_error_m"],
               peak_requested_nm=m["peak_requested_nm"],peak_stress_pa=peaks["stress_pa"]["stress_pa"],
               peak_displacement_m=peaks["displacement_m"]["displacement_m"],min_gap_mm=run["min_gap_mm"],
               clips=m["clip_count" if motion else "clips"],stop=m["stop"],stock_sha256=run.get("stock_sha256") or run["sampled_stock_sha256"]))
    return row


def export(root=ROOT):
    docs,manifest=load(root)
    shelf,retime,hold,full,slow=(docs[k] for k in PINS)
    task=shelf["task"]
    if (task["split"]!="held_out" or task["family"] in shelf["fitting_families"]
        or any(d["task"]!=task or d["adapted_sha256"]!=shelf["adapted_sha256"] for d in docs.values())
        or slow["baseline"]!=full["preparation"]["motion"]
        or hold["baseline_20_tick_trace_sha256"]!=retime["sites"][0]["run"]["trace_sha256"]):
        raise ValueError("Incompatible task, control or embedded execution")
    group=digest(["shelf-family-evaluation-v1",task["family"],task["split"]])
    episodes=[]
    for mode,prep,doc in (("settled",shelf["result"],hold),("original_prefix",full["preparation"],full),
                          ("slow_prefix",full["preparation"],slow)):
        if mode=="settled":
            t=64
            first,second=retime["sites"][0],hold["second"]
            runs=(prep["motion"],prep["hold"],first["run"],hold["hold"],second["run"])
            origins=["arch-choice-shelf-validation"]*2+["shelf-teacher-retime","shelf-teacher-hold","shelf-teacher-hold"]
        else:
            t=96 if mode=="slow_prefix" else 64
            first,second=doc["sites"]
            runs=(doc["motion"],doc["hold"],first["run"],first["hold"],second["run"]) if t==96 else (
                prep["motion"],prep["hold"],first["run"],first["hold"],second["run"])
            origins=["shelf-teacher-slow-prefix" if t==96 else "shelf-teacher-full-prefix"]*5
        props=prep["properties"]
        seeds=[dict(name=r["name"],seed_rad=r["seed_rad"],passes=r["passes"],checks=r["checks"]) for r in prep["starts"]]
        target,=[r for r in prep["starts"] if r["name"]==prep["selected"]]
        protocol=dict(ticks=[t,16,20,4,16],**{k:shelf[k] for k in ("kp","kd","limits","plant_hz","control_hz","payload_kg",
                                                                    "terminal_speed_limit_rad_s","joint_endpoint_limit_rad")})
        stages=[]
        tick=0
        for i,(name,run,count,label) in enumerate(zip(PHASES,runs,protocol["ticks"],origins,strict=True)):
            stages.append(phase(name,run,{2:first,4:second}.get(i),tick,count,label))
            tick+=count
        eid=digest([task["task_id"],props["design_sha256"],protocol,shelf["adapted_sha256"],shelf["folded_start_rad"],target["seed_rad"]])
        episodes.append(dict(episode_id=eid,group_id=group,protocol=protocol,protocol_sha256=digest(protocol),
                    source_record_id=shelf["source_record_id"],task_id=task["task_id"],design_sha256=props["design_sha256"],
                    parent_design_sha256=shelf["donor_design_sha256"] if mode=="settled" else hold["design_sha256"],
                    section=props["beam"]["section"],mass_kg=props["beam"]["mass_kg"],folded_start_rad=shelf["folded_start_rad"],
                    seed_roster=seeds,selected_seed=prep["selected"],selected_q_rad=target["ik"]["retarget_q_rad"],
                    static_path_sha256=digest(prep["static_path"]),static_path_pass=prep["static_path"]["summary"]["sampled_pass"],
                    sequence_pass=doc["sequence_pass"],preparation_released=bool(runs[1] and all(runs[1]["checks"].values())),
                    sites_status=[first["status"] if mode!="settled" else ("passed" if hold["released"] else "failed"),second["status"]],
                    stages=stages))
    ids=[e["episode_id"] for e in episodes]
    traces=[s["execution_sha256"] for e in episodes for s in e["stages"] if s["outcome"]=="observed"]
    if len(set(ids))!=len(ids) or len(set(traces))!=len(traces):
        raise ValueError("Duplicate episode or executed trace")
    return dict(schema="daedalus.shelf_paired_episodes.v1",group_id=group,task=task,split="held_out",
                provenance="reused synthetic shelf_lift evaluation",training_allowed=False,measured_hardware=False,
                policy_sha256=shelf["adapted_sha256"],teacher_content_sha256=hold["teacher_content_sha256"],
                fitting_families=shelf["fitting_families"],source_files=manifest,episodes=episodes)


def validate(document, root=ROOT):
    if encode(document)!=encode(export(root)):
        raise ValueError("Receipt differs from verified source data or split metadata")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate",type=Path)
    args=parser.parse_args()
    if args.validate:
        validate(json.loads(args.validate.read_bytes()))
        print("Verified three shelf episodes")
    else:
        print(encode(export()).decode())
