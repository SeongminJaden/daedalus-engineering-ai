"""Compare a frozen clone across two arch translations using existing 800 Hz wall pairs."""
import json
from . import embodiment_arch_middle_wall as middle

SOURCES = (("embodiment-arch-middle-wall-v1.json","7ddd22513078eb75f307a5a37eb49a032987fbb4059f1e8cdd3ee4eb4fcf2be9"),
           ("embodiment-arch-origin-wall-v1.json","5c3e39415b0ea8b416261c7e7e884d460ba171e69aa7045c778246495a318576"))


def compare(first, second):
    if (first["seed_sha256"]!=second["seed_sha256"] or first["checkpoint_sha256"]!=second["checkpoint_sha256"]
            or first["split"]!=second["split"] or first["split"]!="held_out" or first["task_id"]==second["task_id"]):
        raise ValueError("Unpaired policy, partition, seed or task")
    baseline,=(g for g in first["groups"] if g["adapted"] is False)
    clone,=(r for r in second["results"] if r["policy"]=="clone")
    groups=[]
    for src,group,path_hash,dt in ((first,baseline,baseline["motion_sha256"],first["segment_s"]),
                                    (second,clone,clone["reference_sha256"],clone["segment_s"])):
        rows=[]
        for wall in (2,3):
            case,=(c for c in group["cases"] if c["wall_mm"]==wall)
            effort=case["effort"]
            if effort["status"]!="complete" or [s["time_s"] for s in case["sites"]]!=[i*dt for i in range(4)]:
                raise ValueError("Missing matched deadline evidence")
            rms={j["joint"]:j["rms_nm"] for j in effort["joints"]}
            if len(rms)!=6:
                raise ValueError("Incomplete actuator coverage")
            rows.append(dict(wall_mm=wall,design_sha256=case["design_sha256"],run_sha256=case["run_sha256"],
                passes_all=effort["passes_all"],passing_deadlines=effort["passing_post_start"],
                worst_error_m=max(s["error_m"] for s in case["sites"][1:]),peak_stress_pa=case["peaks"]["peak_stress_pa"]["peak_stress_pa"],
                peak_deflection_m=case["peaks"]["tip_displacement_m"]["tip_displacement_m"],joint_rms_nm=rms,
                governing_rms_nm=max(rms.values())))
        groups.append(dict(task_id=src["task_id"],record_id=src["record_id"],origin_m=src["origin_m"],
                           reference_sha256=path_hash,segment_s=dt,cases=rows))
    walls=[]
    for a,b in zip(groups[0]["cases"],groups[1]["cases"],strict=True):
        if a["design_sha256"]!=b["design_sha256"]:
            raise ValueError("Geometry differs across origins")
        walls.append(dict(wall_mm=a["wall_mm"],passing_routes=sum(r["passes_all"] for r in (a,b)),
            passing_deadlines=sum(r["passing_deadlines"] for r in (a,b)),
            worst={key:max(a[key],b[key]) for key in ("worst_error_m","peak_stress_pa","peak_deflection_m","governing_rms_nm")}))
    return dict(schema="daedalus.arch_wall_origins.v1",sources=dict(SOURCES),split=first["split"],family="arch",
                policy="frozen_clone",checkpoint_sha256=first["checkpoint_sha256"],seed_sha256=first["seed_sha256"],
                groups=groups,wall_summary=walls,missing=[dict(policy="teacher",origin_m=first["origin_m"]),
                dict(policy="adapted_clone",origin_m=second["origin_m"])],
                scope="Two previously evaluated translations of one synthetic family. Policy-specific segment durations "
                      "may differ between origins. Worst observed values are sample maxima without structural allowables.")


def study():
    load=middle.prior.base.retime.policy.segments.load
    return compare(*(load(*source) for source in SOURCES))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
