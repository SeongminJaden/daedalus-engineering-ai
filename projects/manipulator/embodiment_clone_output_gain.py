"""Fit one output gain on authorized training episodes and compare frozen development controls."""
import hashlib
import json
import math

import numpy as np
from . import embodiment_station_anchor_transfer as stations
from . import embodiment_authored_panel_standoff as panel

gate = panel.gate
STATIONS_SHA = "738ec8db38bd5bc7091616dc26e4521d335b81ff1759df1073f1b0e876d40891"
PANEL_SHA = "619e4e5cbfb7dffa1bb514c7d3d5ee0d33aabef0f6aa74582269a5d60a0aebbc"


def fit():
    raw=(gate.data/gate.adapter.bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=gate.prior.TRAIN_FILE_SHA:
        raise ValueError("Training file changed")
    data=json.loads(raw)
    gate.adapter.bc.verify(data)
    if "synthetic_training" not in data["permitted_use"] or any(e["task"]["split"]!="train" for e in data["episodes"]):
        raise ValueError("Training split or permission missing")
    teacher, teacher_file=gate.sim.load_policy(gate.data/gate.prior.TEACHER)
    if teacher_file!=gate.prior.TEACHER_FILE_SHA or data["teacher_sha256"]!=teacher["content_sha256"]:
        raise ValueError("Training teacher mismatch")
    predictions, labels, records=[],[],[]
    for episode in data["episodes"]:
        for i, row in enumerate(episode["samples"]):
            req=gate.adapter.make_request(row["tool_xyz"],row["goal_xyz"])
            response=gate.gated_infer(req)["clone_response"]
            if response is None:
                raise ValueError("Training sample outside original gate")
            predictions.append(response["tool_delta_xyz_m"])
            labels.append(row["action_m"])
            records.append(dict(task_id=episode["task"]["task_id"],family=episode["task"]["family"],
                                sample=i,request_sha256=req["request_sha256"]))
    x,y=np.array(predictions),np.array(labels)
    gain=float(np.sum(x*y)/np.sum(x*x))
    return dict(schema="daedalus.clone_scalar_output_gain.v1",algorithm="least squares scalar, no intercept or tuning",
                gain=gain,training_file_sha256=gate.prior.TRAIN_FILE_SHA,training_content_sha256=data["content_sha256"],
                checkpoint=gate.adapter.contract(),teacher_file_sha256=teacher_file,training_records=records,
                frozen_action_rmse_m=float(np.sqrt(np.mean(np.sum((x-y)**2,axis=1)))),
                adapted_action_rmse_m=float(np.sqrt(np.mean(np.sum((gain*x-y)**2,axis=1)))))


def checked(run,expected):
    doc=run()
    raw=(json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError("Development control changed")
    return doc


def study():
    adapter=fit()
    trained={r["request_sha256"] for r in adapter["training_records"]}
    anchor=checked(stations.study,STATIONS_SHA)
    independent=checked(panel.study,PANEL_SHA)
    inputs=[("support_informed",r["anchor"],r["design"],r["design_sha256"],r["row_id"],
             r["request"],r["gate"],anchor["task"]["seed_q_rad"],r["clone"],r["teacher"]) for r in anchor["rows"]]
    for c in independent["cases"]:
        for r in c["rows"]:
            old=r["after_standoff"]
            inputs.append(("independent_panel","prepared",c["design"],c["design_sha256"],r["row_id"],old["request"],
                           old["decision"],old["seed_q_rad"],old["clone"],old["teacher"]))
    rows=[]
    arms={n:panel.prior._changed_forearm_length(panel.prior.build_arm(),delta) for n,delta in stations.DESIGNS}
    for group,anchor_name,name,design,row_id,req,decision,seed,frozen,teacher in inputs:
        if req["request_sha256"] in trained or panel.prior._digest(arms[name].model_dump(mode="json"))!=design:
            raise ValueError("Overlapping training request or design mismatch")
        verified=gate.gated_infer(req)
        if verified!=decision:
            raise ValueError("Gate or frozen response mismatch")
        response=verified["clone_response"]
        command=adapted=None
        if response is not None:
            command=(np.asarray(req["tool_xyz"])+adapter["gain"]*np.asarray(response["tool_delta_xyz_m"])).tolist()
            adapted=panel.prior.retarget(arms[name],seed,command,req["goal_xyz"])
        rows.append(dict(group=group,anchor=anchor_name,design=name,design_sha256=design,source_row_id=row_id,
                         request=req,gate=verified,seed_q_rad=seed,frozen=frozen,adapted_command_m=command,
                         adapted=adapted,teacher=teacher))
    summary = []
    for group in ("support_informed","independent_panel"):
        for name,_ in stations.DESIGNS:
            paired = [r for r in rows if r["group"]==group and r["design"]==name]
            issued = [r for r in paired if r["gate"]["status"]=="issued"]
            cell = dict(group=group,design=name,opportunities=len(paired),issued=len(issued),
                        abstentions=len(paired)-len(issued))
            for method in ("frozen","adapted"):
                solved = [r[method] for r in issued if r[method]["goal_error_m"] is not None]
                cell[method] = dict(scored_endpoints=len(solved),goal_passes=sum(s["goal_pass"] is True for s in solved),
                    mean_goal_error_m=math.fsum(s["goal_error_m"] for s in solved)/len(solved) if solved else None)
            summary.append(cell)
    return dict(schema="daedalus.clone_output_gain_study.v1",sources=dict(cross_anchor=STATIONS_SHA,panel=PANEL_SHA),
                split="development",scope="Post-gate scalar calibration on synthetic teacher actions",
                adapter=adapter,adapter_sha256=panel.prior._digest(adapter),solver=panel.prior.SETTINGS,
                goal_tolerance_m=panel.prior.TASK_TOL_M,rows=rows,summary=summary)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
