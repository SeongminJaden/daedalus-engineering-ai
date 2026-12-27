"""Offline command benchmark for an authored direction-conditioned annular indexing task."""
import json
import math
import numpy as np
from . import embodiment_trend_residual_policy as trend

fmt=trend.fmt
PARENT=("embodiment-trend-residual-policy-v1.json",
        "c8c2304d356734d21460137781322adb8067398a60eb9286ffb3ca32aac9b2bf")
TRAIN=dict(group="calibration ring",center_m=[.31,-.19,.16],stations=8,phase_deg=0.,radii_m=[.040,.080])
TEST=dict(group="index plate",center_m=[.52,.16,.12],stations=6,phase_deg=15.,radii_m=[.060,.100])
RULE=dict(index_angle_deg=30.,directions=[-1,1],frame="robot base XY",unit="meters",
          observation="vector to fixture center and explicitly requested signed indexing direction",
          label="displacement to next ring waypoint after a signed 30 degree turn at constant radius")
GAP=.004


def dataset(spec):
    rows=[]
    center=np.asarray(spec["center_m"])
    for radius in spec["radii_m"]:
        for i in range(spec["stations"]):
            phi=math.radians(spec["phase_deg"]+360*i/spec["stations"])
            tool=center+radius*np.array([math.cos(phi),math.sin(phi),0.])
            for sign in RULE["directions"]:
                theta=phi+sign*math.radians(RULE["index_angle_deg"])
                waypoint=center+radius*np.array([math.cos(theta),math.sin(theta),0.])
                rows.append(dict(group=spec["group"],direction=sign,station=i,radius_m=radius,
                                 goal_m=center.tolist(),tool_m=tool.tolist(),delta_m=(center-tool).tolist(),
                                 label_m=(waypoint-tool).tolist()))
    return rows


def features(delta,sign):
    if sign not in (-1,1):
        raise ValueError("Missing indexing direction")
    d=np.asarray(delta,dtype=float)
    return np.column_stack((d,sign*np.cross([0.,0.,1.],d)))


def fit(rows):
    if fmt.digest(rows)!=fmt.digest(dataset(TRAIN)):
        raise ValueError("Only registered training labels permitted")
    x=np.vstack([features(r["delta_m"],r["direction"]) for r in rows])
    y=np.concatenate([r["label_m"] for r in rows])
    coeff,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank!=2:
        raise ValueError("Unidentified components")
    scalar_gain=float(np.dot(x[:,0],y)/np.dot(x[:,0],x[:,0]))
    body=dict(coefficient=coeff.round(14).tolist(),matched_scalar_gain=scalar_gain,train_sha256=fmt.digest(rows),rule_sha256=fmt.digest(RULE),
              min_radius_m=min(TRAIN["radii_m"]),max_radius_m=max(TRAIN["radii_m"]),
              support="Planar and within closed training radius range; signed direction required.")
    return dict(body=body,sha256=fmt.digest(body))


def predict(model,delta,sign):
    b=model["body"]
    if fmt.digest(b)!=model["sha256"]:
        raise ValueError("Changed model")
    r=np.linalg.norm(delta)
    if abs(delta[2])>1.e-12 or not b["min_radius_m"]-1e-12<=r<=b["max_radius_m"]+1e-12:
        return None
    return (features(delta,sign)@b["coefficient"]).tolist()


def report(root=fmt.ROOT):
    archive_rows,frozen,linear,radial=trend.training(root)
    train=dataset(TRAIN)
    model=fit(train)
    seal=fmt.digest(dict(train=TRAIN,test=TEST,rule=RULE,spacing_m=GAP,model=model["sha256"]))
    parent=fmt.read(root,*PARENT)
    if parent["adapted"]!=linear or frozen["sha256"]!=parent["comparator_sha256"] or radial["sha256"]!=parent["radial_sha256"]:
        raise ValueError("Different frozen comparators")
    rows=[]
    for r in dataset(TEST):
        # Different signed requests can deliberately share a geometric observation, within each split only.
        goal=np.asarray(r["goal_m"]);delta=np.asarray(r["delta_m"])
        goal_gap=min(math.dist(goal,t["goal_m"]) for t in train+archive_rows)
        delta_gap=min(math.dist(delta,t["delta_m"]) for t in train+archive_rows)
        passed=min(goal_gap,delta_gap)>=GAP
        out=dict(r,geometry_eligible=passed,goal_gap_m=goal_gap,delta_gap_m=delta_gap,physical_result=None)
        commands=dict(kernel=None,trend=None,radial=None,trained_scalar=None,conditioned=None)
        if passed:
            control=trend.prior.score(frozen,radial,archive_rows,r)
            commands.update(kernel=control["command_delta_m"]["regression"],
                            radial=control["command_delta_m"]["radial"],trend=trend.predict(linear,delta),
                            conditioned=predict(model,delta,r["direction"]))
            if commands["conditioned"] is not None:
                commands["trained_scalar"]=(model["body"]["matched_scalar_gain"]*delta).tolist()
        target=np.asarray(r["label_m"])
        projected=delta*np.dot(delta,target)/np.dot(delta,delta)
        out.update(commands_m=commands,errors_m={k:math.dist(v,target) if v is not None else None for k,v in commands.items()},
                   irreducible_radial_error_m=float(np.linalg.norm(target-projected)))
        rows.append(out)
    stats={}
    for mode in rows[0]["commands_m"]:
        issued=[r["errors_m"][mode] for r in rows if r["errors_m"][mode] is not None]
        paired=[r for r in rows if all(v is not None for v in r["errors_m"].values())]
        stats[mode]=dict(total=len(rows),issued=len(issued),excluded=sum(not r["geometry_eligible"] for r in rows),
                         support_abstentions=sum(r["geometry_eligible"] and r["commands_m"][mode] is None for r in rows),
                         common_issued=len(paired),mean_common_error_m=sum(r["errors_m"][mode] for r in paired)/len(paired) if paired else None)
    return dict(schema="daedalus.annular_waypoint_policy.v1",plan_sha256=seal,train=TRAIN,evaluation=TEST,rule=RULE,
                historical_source=dict([PARENT]),parent_training_sources=parent["training_sources"],
                models=dict(kernel=frozen["sha256"],trend=linear["sha256"],radial=radial["sha256"],conditioned=model),
                training_labels=len(train),scores=stats,rows=rows,
                scope="Authored synthetic analytic waypoint labels, distinct training/test rings. Frozen point-goal policies "
                      "receive their original inputs; only the new model receives signed direction and indexing labels. "
                      "The matched scalar ablation uses the same training labels and radius. Frozen comparisons also change supervision. No physical trajectory or hardware outcome.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
