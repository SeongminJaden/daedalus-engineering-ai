"""Offline, source-pinned episode export for three related synthetic detour replays."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]/"docs/physical_ai"
STEM = "embodiment-detour-episodes-v1"
EPISODES = ("detour-nominal-combined","detour-loaded-retime","detour-short-loaded")
PINS = {
    EPISODES[0]:"ad57d6e15c68c74031e80e74926454294d41a35e9ec5859175d01f2fe05dd770",
    EPISODES[1]:"adb4a8514b346acfc9f43bba92cb6fb94f108ba3d17401bbe84992eb99bb6ebf",
    EPISODES[2]:"ea8d32d0f41f074aed4a588db603045fcbc5d873349abaed9386e2ace29305da",
    "sequential-detour-quadruple":"cbef4a18f91c448bd66fccb387da539e0fba15f2dd5cb26194925802a2f623e4",
    "detour-nominal-retarget":"ffe4344869f7234cd301286870bb4a1f0dff2b78fab214e544ba995e800ad40f",
    "sequential-matched-budget":"71c88842121acfaa961a84111c200acb47a166d488f5081e0a9ff5a2b87ba9cf",
}
SPLIT = "reused_synthetic_evaluation"


def encode(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def filename(key):
    return f"embodiment-{key}-v1.json"


def inputs(root):
    sources={}
    for key,expected in PINS.items():
        raw=(root/filename(key)).read_bytes()
        if sha(raw)!=expected:
            raise ValueError(f"Source SHA mismatch: {key}")
        sources[key]=json.loads(raw)
    return sources


def phase_summary(stage, start_s):
    run=stage["run"]
    m=stage["metrics"]
    trace=run["trace"]
    pairs=[(i,p) for i,t in enumerate(stage["stock"]) for p in t["pairs"]]
    if len(pairs)!=10*len(trace) or len(stage["stock"])!=len(trace):
        raise ValueError("Incomplete stock observations")
    bad=[dict(tick=i,pair=p["pair"],status=p["status"]) for i,p in pairs if p["status"]!="positive_gap"]
    failures=[k for k,v in m["checks"].items() if v is False]
    if run["stop"] is not None:
        failures.append("plant_stop")
    if m["clips"]:
        failures.append("command_clipping")
    if bad:
        failures.append("nonadjacent_stock")
    return dict(phase=stage["stage"],start_s=start_s,end_s=start_s+trace[-1]["time_s"],
                completed=run["completed"],stop=run["stop"],error_m=m["error_m"],clipped_commands=m["clips"],
                peak_requested_nm=m["peak_requested_nm"],peak_applied_nm=max(abs(x) for r in trace if r["command"]
                    for x in r["command"]["applied_nm"]),peak_stress_pa=m["peaks"]["stress_pa"]["stress_pa"],
                peak_displacement_m=m["peaks"]["displacement_m"]["displacement_m"],checks=m["checks"],
                min_nonadjacent_gap_mm=min(p["distance_mm"] for _,p in pairs),stock_failures=bad,failure_labels=failures,
                source_stage_sha256=sha(encode(stage)),trace_sha256=sha(encode(trace)),sample_count=len(trace))


def build(sources):
    budget=sources["sequential-matched-budget"]
    donor=sources["sequential-detour-quadruple"]
    nominal=sources["detour-nominal-retarget"]
    goals=[r["goal_m"] for r in donor["rows"]]
    seed=budget["seed_q_rad"]
    cell,=[c for c in budget["cells"] if c["design"]=="short" and c["training_samples"]==28]
    policy=cell["model_sha256"]
    if (donor["identities"]["policy"]!=policy or cell["design_sha256"]!=donor["identities"]["donor"]
        or nominal["policy_sha256"]!=policy or nominal["first_sha256"]!=PINS["sequential-detour-quadruple"]
        or nominal["goals_m"]!=goals):
        raise ValueError("Policy, task or reference lineage mismatch")
    group=sha(encode(dict(route=donor["route"],goals_m=goals,seed_q_rad=seed)))
    rows=[]
    for key in EPISODES:
        d=sources[key]
        short=key==EPISODES[2]
        knots=([r["reference_knots"] for r in donor["rows"]] if short else
               [nominal["first_reference"],nominal["second_reference"]])
        q0=d["stages"][0]["run"]["trace"][0]
        if (d["reference_sha256"]!=sha(encode(knots)) or d["policy_sha256"]!=policy or d["goals_m"]!=goals or
            q0["q_rad"]!=seed or q0["qd_rad_s"]!=[0.]*6 or
            (short and (d["donor_ids"]!=donor["identities"] or d["nominal_source_sha256"]!=PINS[EPISODES[1]])) or
            (not short and d["design_sha256"]!=sources[EPISODES[0]]["design_sha256"])):
            raise ValueError(f"Unpaired design, goals, policy, seed or joint references: {key}")
        protocol=d.get("protocol",{})
        limits=d["limits"] if short else {k:v for k,v in protocol.items() if "limit" in k or "cap" in k}
        control_hz,plant_hz=(d["controller_hz"],d["plant_hz"]) if short else (protocol["control_hz"],protocol["plant_hz"])
        payload=d["payload_kg"] if "payload_kg" in d else protocol["payload_kg"]
        clock=0.
        phases=[]
        for i,stage in enumerate(d["stages"]):
            phases.append(phase_summary(stage,clock))
            clock+=sum(d["periods"][i])/control_hz
            if clock!=d["deadlines_s"][i]:
                raise ValueError("Phase duration mismatch")
        rows.append(dict(schema="daedalus.detour_episode.v1",episode_id=key,group_id=group,split=SPLIT,
            task=donor["route"],goals_m=goals,seed_q_rad=seed,seed_qd_rad_s=q0["qd_rad_s"],design="short" if short else "nominal",
            design_sha256=d["design_sha256"],reference_sha256=d["reference_sha256"],policy_sha256=policy,
            donor_design_sha256=cell["design_sha256"],policy_training_records=28,
            command_provenance="saved synthetic ridge-clone targets; planner joint detour and feedback execution",
            command_sha256=[sha(encode(r["frozen_policy_command"])) for r in donor["rows"]],
            payload_kg=payload,tcp_offset_m=d.get("tcp_offset_m") if payload else None,
            wall_mm=4.5,base_section_mm=[90,150],control_hz=control_hz,plant_hz=plant_hz,periods=d["periods"],
            deadlines_s=d["deadlines_s"],limits=limits,release_checks=d["release_checks"],eligible=d["route_eligible"],
            phases=phases,source_file=filename(key),source_sha256=PINS[key]))
    return rows


def render(root=ROOT):
    rows=build(inputs(root))
    data=b"".join(encode(r)+b"\n" for r in rows)
    manifest=dict(schema="daedalus.detour_episode_manifest.v1",jsonl_file=STEM+".jsonl",jsonl_sha256=sha(data),
                  episode_count=len(rows),groups=[dict(group_id=rows[0]["group_id"],split=SPLIT,episodes=list(EPISODES))],
                  role="one reused synthetic task and seed; evaluation only",sources={filename(k):v for k,v in PINS.items()})
    return data,(json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()


def validate(root, output):
    expected=render(root)
    paths=[output/(STEM+".jsonl"),output/(STEM+"-manifest.json")]
    for path,raw in zip(paths,expected,strict=True):
        if path.read_bytes()!=raw:
            raise ValueError(f"Export differs from pinned episodes or group assignment: {path.name}")


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    ap.add_argument("--verify",action="store_true")
    args=ap.parse_args()
    if args.verify:
        validate(ROOT,args.output)
    else:
        data,manifest=render()
        args.output.mkdir(parents=True,exist_ok=True)
        (args.output/(STEM+".jsonl")).write_bytes(data)
        (args.output/(STEM+"-manifest.json")).write_bytes(manifest)
