"""Compare two shoulder drives and two TCP measurement treatments on the same point task."""
import json

import numpy as np
from . import embodiment_tcp_scale_feedback as feedback

io,prior,enc=feedback.io,feedback.prior,feedback.enc
AK70_ROWS=("embodiment-tcp-scale-feedback-v1.json","20d8f49e292def6031239990e603044d463939a2434225822190a50473ea0e4b")
MODES=("uncorrected","corrected")
GATES={"completed","unclipped","stock","stress_pa","displacement_m","tracking","mass","torque_budget","stress_budget"}


def choose(rows):
    decisions={}
    for experiment,drives,modes in (
        ("baseline",("ak80",),("uncorrected",)),
        ("design_only",("ak80","ak70"),("uncorrected",)),
        ("calibration_only",("ak80",),MODES),
        ("joint",("ak80","ak70"),MODES)):
        eligible,unknown=[],[]
        for drive in drives:
            for mode in modes:
                if (drive,mode) not in rows:
                    unknown.append([drive,mode])
                    continue
                row=rows[drive,mode]
                checks=row["summary"]["checks"]
                if set(checks)!=GATES or any(type(v) is not bool for v in checks.values()):
                    unknown.append([drive,mode])
                    continue
                if row["summary"]["status"]=="passed" and all(row["summary"]["checks"].values()):
                    eligible.append((row["mass_kg"],row["summary"]["peak_requested_nm"],drive,mode))
        best=min(eligible,default=None)
        decisions[experiment]=dict(observed_eligible=[list(r[2:]) for r in sorted(eligible)],
            unknown=unknown,selected=list(best[2:]) if best else None)
    return decisions


# Retrospective enumeration order. Every trial reserves one 64-tick slot.
ORDERS={
    "design_only":(("ak80","uncorrected"),("ak70","uncorrected")),
    "calibration_only":(("ak80","uncorrected"),("ak80","corrected")),
    "joint":(("ak80","uncorrected"),("ak70","uncorrected"),
             ("ak80","corrected"),("ak70","corrected")),
}


def budget_replay(rows):
    results={}
    for experiment,order in ORDERS.items():
        points={}
        for cap in range(1,5):
            examined=order[:cap]
            seen={key:rows[key] for key in examined if key in rows}
            choice=choose(seen)[experiment]
            points[str(cap)]=dict(evaluated=[list(k) for k in examined if k in rows],
                missing=[list(k) for k in examined if k not in rows],
                unexamined=[list(k) for k in order[cap:]],selected=choice["selected"],
                reserved_ticks=64*cap,used_slots=len(seen))
        results[experiment]=points
    return dict(order={k:[list(pair) for pair in v] for k,v in ORDERS.items()},
                budgets=results,scope="Retrospective fixed-order replay of recorded trials. "
                "One slot reserves 64 controller ticks; no additional simulations or equal wall-time claim.")


def report():
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    refs=(AK70_ROWS,prior.transfer.AK70,prior.drive.controls.CONTROL,prior.CAL,src.NOMINAL,src.parent.PREP)
    archive,ak70,ak80,cal,donor,prep=map(io.pinned,refs)
    feedback.validate(archive)
    p70,p80=ak70["plan"],ak80["plan"]
    s70=prior.transfer.release(ak70)
    _,s80,target=prior.drive.controls.inputs(ak80)
    f=archive["plan"]
    shared=("goal_m","rates_hz","payload_kg","caps","limits","policy_sha256")
    if (any(p70[k]!=p80[k] or f[k]!=p70[k] for k in shared)
            or any(p70[k]!=p80[k] for k in ("reset","clock_ticks","section_mm"))
            or f["release_sha256"]!=io.digest(s70) or f["design"]!=p70["design"]
            or f["reference_sha256"]!=ak70["run"]["source_reference_sha256"]
            or f["damping_m_per_rad"]!=feedback.DAMPING or f["ticks"]!=64
            or f["sources"]!=dict((prior.transfer.AK70,prior.CAL,src.NOMINAL,src.parent.PREP))
            or p70["design"]["arm_sha256"]!=p80["design"]["arm_sha256"]):
        raise ValueError("Unmatched plant, controller, reference or release")
    adapter=cal["models"]["sensor_scale_xyz"]
    if io.digest(adapter["body"])!=f["adapter_sha256"] or adapter["sha256"]!=f["adapter_sha256"]:
        raise ValueError("Calibration changed")
    rot,_=prior.adapter.demo.frame(prior.adapter.PLAN["evaluation_frame"])
    sensor=dict(rotation=rot,scale=np.asarray(prior.adapter.PLAN["sensor_scale_xyz"]),
                coeff=np.asarray(adapter["body"]["coefficients"]))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),p80["section_mm"])
    if geo.properties(arm)!=ak70["properties"] or prep["limits"]!=p80["limits"]:
        raise ValueError("Different arm or limits")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    plan=dict(sources=dict(refs),protocol={k:p80[k] for k in shared},ticks=64,damping_m_per_rad=feedback.DAMPING,
              modes=MODES,adapter_sha256=f["adapter_sha256"],feedback=f["feedback"],designs=dict(ak70=p70["design"],ak80=p80["design"]),
              release_sha256=dict(ak70=io.digest(s70),ak80=io.digest(s80)),
              reference_sha256=dict(ak70=f["reference_sha256"],ak80=ak80["run"]["source_reference_sha256"]),
              objective="Pass all original gates, then minimum forearm-plus-drive mass, then peak requested torque.")
    seal=io.digest(plan)
    rows={}
    for mode in MODES:
        source=archive["cases"][mode]
        if source["run"]["source_reference_sha256"]!=plan["reference_sha256"]["ak70"]:
            raise ValueError("Invalid reused reference")
        rows["ak70",mode]=dict(mass_kg=p70["design"]["mass_kg"],summary=source["summary"],
            source=AK70_ROWS[0],pointer="/cases/"+mode+"/run",run=None)
        run=feedback.movement(arm,stock,s80,target,p80["goal_m"],p80["design"]["inertia_kg_m2"],prep,sensor,mode)
        enc.comparison.verify_trace(run,s80)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=plan["reference_sha256"]["ak80"]:
            raise ValueError("Changed new-run reference")
        checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
        caps=p80["caps"]
        checks.update(mass=p80["design"]["mass_kg"]<=caps["mass_kg"],
                      torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],stress_budget=run["stress_pa"]<=caps["stress_pa"])
        if set(checks)!=set(source["summary"]["checks"]):
            raise ValueError("Physical gate roster mismatch")
        summary=prior.drive.controls.summarize(run,checks)
        observations=[r["observation"] for r in run["trace"] if r["command"] is not None]
        summary.update(measured_ticks=len(observations),max_sensor_error_m=max(o["sensor_error_m"] for o in observations))
        rows["ak80",mode]=dict(mass_kg=p80["design"]["mass_kg"],summary=summary,source=None,run=run)
    return dict(schema="daedalus.tcp_scale_drive_pair.v1",plan=plan,plan_sha256=seal,
                decisions=choose(rows),budget_replay=budget_replay(rows),cases=[dict(drive=d,mode=m,**r) for (d,m),r in rows.items()],
                scope="One reused synthetic task. Same feedback law and motion clock; drive-specific achieved release, IK and "
                      "reference. Calibration affects ongoing relative TCP observations; entry policy is fixed. "
                      "No fresh holdout, noisy-sensor generalization, installed-drive assessment or physical trial.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
