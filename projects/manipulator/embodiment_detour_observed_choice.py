"""Screen observed detour episodes under a caller's explicit group, load and budgets."""
import argparse
import json
import math
from pathlib import Path
from . import embodiment_detour_episodes as package

GROUP = "8643de4548b108dc4751e7c1f061626b068f4752fe49e1e4b7bc2b05982e7523"
MANIFEST_SHA = "3506b884f8b26ed6c1aba09fc375434f62097310c274401d3848e0fdc4568980"
DATA_SHA = "40d3e3d3b61d6116b27c7a95f1bca237e24da791c05af10a13273d7b65ca56d9"
REPORT = package.ROOT/"embodiment-detour-observed-choice-v1.json"
FIELDS = {"tracking_m":"error_m","requested_nm":"peak_requested_nm","stress_pa":"peak_stress_pa",
          "displacement_m":"peak_displacement_m","min_gap_mm":"min_nonadjacent_gap_mm"}


def read_verified(root):
    m=(root/(package.STEM+"-manifest.json")).read_bytes()
    raw=(root/(package.STEM+".jsonl")).read_bytes()
    if package.sha(m)!=MANIFEST_SHA or package.sha(raw)!=DATA_SHA:
        raise ValueError("Unexpected package digest")
    package.validate(root,root)
    return json.loads(m),[json.loads(line) for line in raw.splitlines()]


def assess(row, deadline, budgets):
    failed,missing=[],[]
    if row["deadlines_s"][-1]>deadline:
        failed.append("scheduled_completion_after_deadline")
    phases=row.get("phases",[])
    if [s.get("phase") for s in phases]!=["first","hold","second"]:
        missing.append("complete_three_phase_execution")
    for s in phases:
        name=s["phase"]
        if s.get("completed") is False or s.get("stop"):
            failed.append(name+".plant_stop")
        elif s.get("completed") is None:
            missing.append(name+".completion")
        for criterion,field in FIELDS.items():
            value,limit=s.get(field),budgets[criterion]
            if value is None or not math.isfinite(value) or limit is None:
                missing.append(name+"."+criterion)
            elif (value<limit if criterion=="min_gap_mm" else value>limit):
                failed.append(name+"."+criterion)
        for field in ("stock_failures","clipped_commands"):
            if s.get(field) is None:
                missing.append(name+"."+field)
            elif s[field]:
                failed.append(name+"."+field)
    release=row.get("release_checks")
    if not release or any(v is None for v in release.values()):
        missing.append("hold_release")
    if release and any(v is False for v in release.values()):
        failed.append("hold_release")
    status="rejected" if failed else "unassessed" if missing else "eligible"
    score=([phases[-1]["end_s"],max(s["peak_requested_nm"] for s in phases)] if status=="eligible" else None)
    return dict(episode=row["episode_id"],design=row["design"],design_sha256=row["design_sha256"],
                reference_sha256=row["reference_sha256"],policy_sha256=row["policy_sha256"],source_sha256=row["source_sha256"],
                status=status,failed=failed,missing=missing,source_eligible=row["eligible"],rank_values=score)


def decide(group_id,payload_kg,deadline_s,budgets,root=package.ROOT):
    manifest,rows=read_verified(root)
    if group_id not in [g["group_id"] for g in manifest["groups"]]:
        raise ValueError("Unknown task/seed group")
    if set(budgets)!=set(FIELDS):
        raise ValueError("Supply every budget; use null for an unknown limit")
    for value in (payload_kg,deadline_s,*[v for v in budgets.values() if v is not None]):
        if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or value<0:
            raise ValueError("Expected finite nonnegative inputs")
    selected=[r for r in rows if r["group_id"]==group_id and r["payload_kg"]==payload_kg]
    results=[assess(r,deadline_s,budgets) for r in selected]
    feasible=[r for r in results if r["status"]=="eligible"]
    levels=sorted(set(tuple(r["rank_values"]) for r in feasible))
    ranking=[[r["episode"] for r in feasible if tuple(r["rank_values"])==level] for level in levels]
    status=("unobserved_payload" if not results else "eligible_observed" if feasible else
            "insufficient_evidence" if any(r["status"]=="unassessed" for r in results) else "all_observed_rejected")
    return dict(group_id=group_id,payload_kg=payload_kg,latest_completion_s=deadline_s,budgets=budgets,
                status=status,ranked_eligible=ranking,candidates=results,
                qualification={"continuous_clearance":None,"hardware":None,"material_allowable":None})


def report():
    budgets=dict(tracking_m=.001,requested_nm=4.,stress_pa=100000.,displacement_m=.5e-6,min_gap_mm=0.)
    return dict(schema="daedalus.detour_observed_choice.v1",manifest_sha256=MANIFEST_SHA,jsonl_sha256=DATA_SHA,
                rank_order=["earliest recorded completion","lowest peak absolute requested torque"],
                decisions=[decide(GROUP,p,4.625,budgets) for p in (0.,.125,.25)])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query",type=Path,help="JSON object with group_id, payload_kg, deadline_s and budgets")
    args=parser.parse_args()
    output=decide(**json.loads(args.query.read_text())) if args.query else report()
    print(json.dumps(output,indent=2,sort_keys=True,allow_nan=False))
