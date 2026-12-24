"""Transfer donor Cartesian policies to the registered taller base with matched model feedback."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_sequential_base_repair as repair

baseline = repair.baseline
paired = baseline.choice.paired
digest = baseline.digest
REPAIR_SHA = "e44fc20be96cf781c88f9ec3d429b1f5aa119822698b996586972173aa5893d5"
REPAIR_PATH = repair.STOCK_PATH.with_name("embodiment-sequential-base-repair-v1.json")


def transferred_request(donor, plant, model, ids, q, goal):
    """Check each identity separately before evaluating a donor policy with candidate FK."""
    if (model["design_sha256"] != ids["donor"] or digest(model) != ids["policy"]
        or digest(donor.model_dump(mode="json")) != ids["donor"]
        or digest(plant.model_dump(mode="json")) != ids["plant"]):
        raise ValueError("Unregistered donor, plant or policy")
    observed = forward_kinematics(plant,q)
    original = forward_kinematics(donor,q)
    if any(not np.array_equal(frame,original.link_transforms[n])
           for n,frame in observed.link_transforms.items()):
        raise ValueError("Donor and candidate link frames differ")
    xyz = observed.tool_position().tolist()
    req = paired.source.gate.adapter.make_request(xyz, list(goal))
    if any(np.array_equal(np.subtract(goal,xyz),p) for p in model["support"]):
        raise ValueError("Evaluation displacement occurs in training")
    return req, paired.source.issue(model,req,ids["donor"])


def route(donor, plant, model, ids, goals):
    q, v = list(paired.seq.transfer.SEED), [0.]*6
    rows = []
    for i,goal in enumerate(goals):
        blocked = bool(rows) and rows[-1]["status"] != "pass"
        row = dict(index=i,goal_m=goal,deadline_s=.625*(i+1),status="blocked_by_prior_waypoint",
                   request=None,gate=None,ik=None,run=None,beam=None,end_q_rad=None)
        rows.append(row)
        if blocked:
            continue
        request,gate = transferred_request(donor,plant,model,ids,q,goal)
        row.update(start_q_rad=q,start_qd_rad_s=v,request=request,gate=gate,status="abstained")
        if gate["command_m"] is None:
            continue
        ik = paired.source.panel.prior.retarget(plant,q,gate["command_m"],goal)
        row.update(ik=ik,status="ik_unavailable")
        if ik["status"]!="converged" or not ik["within_limits"]:
            continue
        run = paired.seq.leg(plant,q,v,ik["q_rad"],goal)
        beam = paired.seq.schedule.parent.beam.evaluate(plant,run,paired.source.CAPS["peak_root_stress_pa"],
                                                        paired.source.CAPS["peak_tip_displacement_m"])
        row.update(run=run,beam={k:w for k,w in beam.items() if k!="samples"},
                   beam_samples_sha256=digest(beam["samples"]),status=beam["status"] if run["completed"] else "stopped")
        if run["completed"]:
            q,v=run["trace"][-1]["q_rad"],run["trace"][-1]["qd_rad_s"]
            row.update(end_q_rad=q,end_qd_rad_s=v)
    return rows


def study():
    evidence = paired.bundle.pinned(REPAIR_PATH,REPAIR_SHA)
    budget = paired.bundle.pinned(baseline.BUDGET_PATH,baseline.BUDGET_SHA)
    short = paired.bundle.pinned(paired.bundle.DEFAULT,paired.bundle.BUNDLE_SHA)
    runs = []
    for name,delta in (("short",-.02),("nominal",0.)):
        control = next(c for c in budget["cells"] if c["design"]==name and c["training_samples"]==28)
        variants = next(d["variants"] for d in evidence["designs"] if d["name"]==name)
        ids=dict(donor=variants[0]["design_sha256"],plant=variants[1]["design_sha256"],policy=control["model_sha256"])
        donor=baseline.stock._changed_forearm_length(baseline.stock.build_arm(),delta)
        plant=donor.model_copy(deep=True)
        plant.link("base_column").genome.section.outer_height_m=variants[1]["height_mm"]/1000
        model=short["model"] if name=="short" else budget["model"]
        if ids["donor"] != control["design_sha256"] or budget["routes_sha256"] != digest(paired.ROUTES):
            raise ValueError("Reference plant or routes changed")
        for route_name,goals in paired.ROUTES.items():
            rows=route(donor,plant,model,ids,goals)
            source=[r for r in control["rows"] if r["route"]==route_name]
            if rows[0]["request"]!=source[0]["request"] or rows[0]["gate"]!=source[0]["gate"]:
                raise ValueError("First request failed paired parity")
            runs.append(dict(design=name,route=route_name,identities=ids,baseline=source,rows=rows))
    return dict(schema="daedalus.sequential_base_dynamics.v1",repair_sha256=REPAIR_SHA,budget_sha256=baseline.BUDGET_SHA,
                short_bundle_sha256=paired.bundle.BUNDLE_SHA,protocol=budget["protocol"],routes_sha256=budget["routes_sha256"],
                seed_q_rad=budget["seed_q_rad"],transfer="Donor policy on candidate FK; candidate IK, controller, plant and beam.",
                runs=runs)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
