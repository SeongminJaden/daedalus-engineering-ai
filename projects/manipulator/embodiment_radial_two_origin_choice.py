"""Select among observed frozen radial-policy designs under the registered two-origin protocol."""
import json
from . import embodiment_radial_origin_pair as pair

first, transfer, choice = pair.first, pair.transfer, pair.choice
RADIAL_FIRST = "2d0bc0551cb2a6c36594a530a388ab88a611d0af58a342ba76b13527a29e371b"
RADIAL_SECOND = "f3c0b900dbcb88227a3ad600c913ee1830e9c71195880dae4f5991c5162ba18d"
ARCHIVE = pair.ARCHIVE.with_name("embodiment-radial-two-origin-choice-v1.json")


def audit():
    pin = pair.radial.previous.pinned
    a = pin(first.ARCHIVE,RADIAL_FIRST)
    b = pin(pair.ARCHIVE,RADIAL_SECOND)
    settled = first.settled
    prep = settled.prep
    rest = prep.task.rest
    inputs = {first.ARCHIVE.name:RADIAL_FIRST,pair.ARCHIVE.name:RADIAL_SECOND,
              settled.ARCHIVE.name:transfer.SHA,transfer.ARCHIVE.name:choice.SHA,
              prep.ARCHIVE.name:settled.SHA,rest.ARCHIVE.name:prep.task.SHA}
    p = pin(settled.ARCHIVE,transfer.SHA)
    q = pin(transfer.ARCHIVE,choice.SHA)
    motions = pin(prep.ARCHIVE,settled.SHA)
    starts = pin(rest.ARCHIVE,prep.task.SHA)
    if (a["sources"][settled.ARCHIVE.name]!=transfer.SHA or b["sources"][transfer.ARCHIVE.name]!=choice.SHA
            or a["sources"][pair.radial.ARCHIVE.name]!=b["sources"][pair.radial.ARCHIVE.name]
            or a["task"]!=p["task"] or b["task"]!=q["task"] or a["task"]!=q["original_task"]
            or a["task"]["task_id"]==b["task"]["task_id"] or a["task"]["xyz_m"][0]==b["task"]["xyz_m"][0]
            or any(t["task"]["family"]!="arch" or t["task"]["split"]!="held_out" for t in (a,b))
            or any(any(s[k]!=a[k] for s in (b,p,q)) for k in ("limits","control_hz","plant_hz","payload_kg","kp","kd"))):
        raise ValueError("Incompatible task groups, policy or protocol")
    candidates = {}
    for name,second in b["cases"].items():
        design = second["design_sha256"]
        initial = starts["cases"][name]
        selected = initial["options"][initial["selected"]]
        motion, = [r for r in motions["cases"][name]["runs"] if r["ticks"]==64]
        if (design!=q["cases"][name]["properties"]["design_sha256"] or design!=p["cases"][name]["design_sha256"]
                or design!=initial["design_sha256"]["40x80x3.5"] or selected["mass_kg"]!=second["forearm_mass_kg"]
                or second["handoff"]!=q["cases"][name]["hold"]["terminal"]
                or name=="short" and (design!=a["design_sha256"] or a["handoff"]!=p["cases"][name]["hold"]["terminal"])):
            raise ValueError("Design or handoff mismatch")
        origins=[]
        for src,parent,rows,move,static in (
                (a,p,a["radial"] if name=="short" else None,motion,selected["summary"]["sampled_pass"]),
                (b,q,second["sites"],q["cases"][name]["motion"],q["cases"][name]["static_path"]["summary"]["sampled_pass"])):
            if rows is None:
                origins.append(dict(task_id=src["task"]["task_id"],status="unassessed",eligible=False,
                                    reasons=["missing_radial_execution"],sites=None,passed_goals=None,
                                    completion_s=None,measurements=[]))
                continue
            for row in rows:
                if row["request"] and row["request"]["model_sha256"]!=b["model_sha256"]:
                    raise ValueError("Executed policy mismatch")
            case = dict(parent["cases"][name],sites=rows,sequence_pass=all(s["status"]=="passed" for s in rows))
            assessed = choice.assess(src["task"],case,move,static,parent)
            origins.append(dict(assessed,status="passed" if assessed["eligible"] else "failed"))
        measurements=[m for o in origins for m in o["measurements"]]
        eligible=all(o["eligible"] for o in origins)
        costs=dict(forearm_mass_kg=second["forearm_mass_kg"],worst_completion_s=max(o["completion_s"] for o in origins) if eligible else None,
                   worst_requested_nm=max(m["requested_nm"] for m in measurements),
                   worst_stress_pa=max(m["stress_pa"] for m in measurements))
        candidates[name]=dict(design_sha256=design,origins=origins,eligible=eligible,costs=costs,
                              observed_passed_goals=sum(o["passed_goals"] or 0 for o in origins),required_goals=6)
    if set(candidates)!={"short","nominal"}:
        raise ValueError("Missing design roster")
    return dict(schema="daedalus.radial_two_origin_choice.v1",sources=inputs,candidates=candidates,
                decision=choice.decide(candidates),model_sha256=b["model_sha256"],limits=a["limits"],
                task_groups=[a["task"],b["task"]],cost_order=choice.COSTS,
                scope="Observed synthetic preparation, hold and radial task phases; one reused held-out family")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
