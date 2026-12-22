"""Screen ground and nonadjacent stock envelopes at actual inspection rollout ticks."""
import json
from itertools import combinations
from . import embodiment_development_posture_task as task

SOURCE = ("embodiment-development-posture-task-v1.json",
          "4c2b69c3f08e01c57e335433035687b36222ab002580b5ee86e1251eacd78da9")
geometry = task.postures.prior.transition


def checks(arm, q):
    names = [joint.child for joint in arm.actuated_joints()]
    stock,pedestal = geometry.boxes(arm,q,names)
    for name in names[1:]:
        margin = geometry.ground_gap(stock[name])
        yield dict(channel="ground_m",link=name,margin_m=margin,passes=margin>0)
    for i,j in combinations(range(len(names)),2):
        if j==i+1:
            continue
        left,right=names[i],names[j]
        for channel,first in (("self_stock_m",stock[left]),("self_pedestal_m",pedestal if i==0 else stock[left])):
            result=geometry.box_projection_margin(*first,*stock[right])
            yield dict(channel=channel,pair=[left,right],status=result["status"],
                       margin_m=result["projection_margin_m"]-result["roundoff_guard_m"],passes=result["status"]=="separated")


def screen(arm,source):
    samples=[]
    for row,dyn in zip(source["rollout"],source["dynamics"],strict=True):
        if row["row_id"]!=dyn["source_row_id"] or task.model._digest(arm.model_dump(mode="json"))!=row["design_sha256"]:
            raise ValueError("State or design identity mismatch")
        evaluated=list(checks(arm,row["q_rad"]))
        failures=[w for w in evaluated if not w["passes"]]
        worst={k:min((w for w in evaluated if w["channel"]==k),key=lambda w:w["margin_m"])
               for k in ("ground_m","self_pedestal_m","self_stock_m")}
        samples.append(dict(step=row["step"],time_s=row["time_s"],source_row_id=row["row_id"],
                            dynamic_status=dyn["status"],dynamic_passes=dyn["dynamic_passes"],
                            primary_passes=all(w["channel"]=="self_stock_m" for w in failures),
                            failures=failures,worst=worst))
    return dict(primary_passing_ticks=sum(r["primary_passes"] for r in samples),samples=samples)


def study():
    selected=task.postures.prior.load(*SOURCE)
    original=task.postures.prior.load(*task.postures.prior.SOURCE)
    cases=[]
    for s,o in zip(selected["cases"],original["cases"],strict=True):
        arm=task.model._changed_forearm_length(task.model.build_arm(),s["forearm_change_m"])
        if s["original_task_run_id"]!=o["rollout"][0]["run_id"]:
            raise ValueError("Unmatched original posture")
        cases.append(dict(forearm_change_m=s["forearm_change_m"],selected=screen(arm,s),original=screen(arm,o)))
    result=dict(schema="daedalus.inspection_task_geometry.v1",source_sha256=SOURCE[1],
                original_source_sha256=task.postures.prior.SOURCE[1],cases=cases,
                scope="Sampled geometry at task ticks only, 50 ms apart. Y=0 ground against moving outer boxes; vertical pedestal and guarded nonadjacent link box projection screen. Local +X base is a separate sensitivity case. Adjacent links, tools beyond modeled links, cables, swept motion and hardware unassessed.")
    return dict(result,content_sha256=task.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
