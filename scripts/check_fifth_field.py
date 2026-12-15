"""Check the 292.5 degree bushing inspection against a finite square field."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets, read_spots, window_masks
from scripts.check_probe_order import protected_by_votes


def field_widths(points,roll,radius,drift=0):
    """Minimum square sides containing each world-aligned spot over a roll interval."""
    shifts = np.arange(-50,51,5)
    centers = points + np.array([(x,z) for x in shifts for z in shifts])[:,None,:]
    # A world-axis drift box expands the spot by its half-width on each side.
    corners = centers[:,:,None,:]+(40+drift)*np.array([[-1,-1],[-1,1],[1,-1],[1,1]])
    if radius==0 and roll%90==0:
        # Preserve exact contact at the field edge for axis-aligned boxes.
        return 2*np.abs(corners).max(axis=(2,3))
    x,z = corners.transpose(3,0,1,2)
    # The square repeats every quarter turn. Find the nearest field axis
    # and subtract the rotation available to bring it toward this corner.
    gap = np.abs((np.arctan2(z,x)-np.deg2rad(roll)+np.pi/4)%(np.pi/2)-np.pi/4)
    return 2*(np.hypot(x,z)*np.cos(np.maximum(0,gap-np.deg2rad(radius)))).max(axis=2)


def drift_bound(relative,roll,radius,outliers,required):
    """Find adjacent whole-micrometre budgets for a common subset of visible sites."""
    def missing(drift):
        visible = field_widths(relative,roll,radius,drift)<=4500
        return [name for name,hits in outliers.items()
                if (hits & visible).sum(axis=1).min()<required[name]]

    low,high = 0,2251
    if missing(low) or not missing(high):
        raise ValueError("Expected a passing control and a failing oversized drift")
    while high-low>1:
        mid = (low+high)//2
        if missing(mid):
            high = mid
        else:
            low = mid
    # One field displacement affects all sites together. Seek a single
    # feasible clipping pattern before calling a lost guarantee a failure.
    lost = missing(high)
    witnesses = {}
    for theta in sorted({roll-radius,roll,roll+radius}):
        for dx,dz in ((-high,-high),(-high,high),(high,-high),(high,high)):
            visible = field_widths(relative-[dx,dz],theta,0)<=4500
            for name in lost:
                retained = (outliers[name] & visible).sum(axis=1)
                i = int(retained.argmin())
                if retained[i]<required[name] and name not in witnesses:
                    witnesses[name] = dict(roll_deg=theta,field_shift_um=[dx,dz],
                        registration_um=[5*(i//21)-50,5*(i%21)-50],
                        reliable=int(retained[i]),required=required[name])
    return dict(roll_deg=roll,radius_deg=radius,last_confirmed_um=low,
                first_unconfirmed_um=high,unconfirmed=lost,witnesses=witnesses)


def inspect_direction(scenes,prior,angle,reference,step):
    c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    rotation = np.array([[c,s],[-s,c]])
    offsets = np.array(prior["offsets_um"])
    if not all(m[45].all() for m in window_masks(offsets)):
        raise ValueError("Cardinal pattern clipped")
    relative = (mirrored_offsets(offsets)-[-1000,1985]) @ rotation
    points = (mirrored_offsets(offsets)+[17005,-1985]) @ rotation
    outliers = {}
    for row in prior["rows"]:
        name = row["name"]
        tray,j = map(int,name.split("-")[1:])
        axis = np.array([(.06,.33,.60,.87)[tray]+(j%3-1)*.07,-.62-(j//3-1)*.07])
        source,export = [read_spots(scene,name,axis,points,step) for scene in scenes]
        limit,bound = prior["height_gate_mm"],prior["depth_bound_mm"]
        if (np.abs(source)+bound>limit).any():
            raise ValueError("Source exceeded height gate")
        hits = np.abs(export)-bound>limit
        if hits.sum(axis=1).min()!=reference[name]:
            raise ValueError("Unclipped control changed")
        outliers[name] = hits

    return relative,outliers


def schedule_bound(fields,counts,fifth_roll,radius):
    """Allow independent field placement at every visit, including the cardinal poses."""
    rolls = [45]*4+[fifth_roll]
    def evaluate(drift,concrete=False,side=4500):
        totals = {name:[] for name in fields[0][1]}
        for (points,hits),roll,n in zip(fields,rolls,counts,strict=True):
            if concrete:
                masks = [field_widths(points-[x,z],theta,0)<=side
                         for theta in sorted({roll-radius,roll,roll+radius})
                         for x in (-drift,drift) for z in (-drift,drift)]
            else:
                masks = [field_widths(points,roll,radius,drift)<=side]
            for name,h in hits.items():
                totals[name].append(n*int(min((h & m).sum(axis=1).min() for m in masks)))
        return {k:v for k,v in totals.items() if not protected_by_votes(v,2)}

    low,high = -1,2251
    while high-low>1:
        mid = (low+high)//2
        if evaluate(mid):
            high = mid
        else:
            low = mid
    # Invert the same test for a specified 200 µm per-axis drift.
    widths = [field_widths(points,roll,radius,200) for (points,_),roll in zip(fields,rolls)]
    left,right = 0,int(np.ceil(max(w.max() for w in widths)))
    while right-left>1:
        mid = (left+right)//2
        if evaluate(200,side=mid):
            left = mid
        else:
            right = mid
    return dict(fifth_roll_deg=fifth_roll,all_roll_radius_deg=radius,
                side_for_200um_drift_um=right,smaller_side_counterexamples=evaluate(200,True,left),
                last_confirmed_um=low if low>=0 else None,first_unconfirmed_um=high,
                unconfirmed=list(evaluate(high)),corner_counterexamples=evaluate(high,True))


def split_fields(fields,angles,radius,*,offsets=(-1000,0,1000),moves=None):
    """Fit a shared schedule with up to three field centers per direction."""
    from itertools import combinations
    from scipy.optimize import Bounds,LinearConstraint,milp

    names = list(fields[0][1])
    width = len(offsets)
    columns = []
    for (points,hits),angle in zip(fields,angles,strict=True):
        roll = (angle+45)%90
        tangent = np.array([-np.sin(np.deg2rad(angle)),np.cos(np.deg2rad(angle))])
        for delta in offsets:
            visible = field_widths(points-delta*tangent,roll,radius,200)<=4500
            columns.append([int((hits[name]&visible).sum(axis=1).min()) for name in names])
    minima = np.array(columns).T
    # One faulty angle and one surviving positive angle may be discarded.
    # Every other triple must withstand two additional missing readings.
    triples = list(combinations(range(5),3))
    matrix = np.vstack([minima*np.repeat([a in group for a in range(5)],width) for group in triples])
    n = matrix.shape[1]
    objective = np.ones(n)
    constraints = [LinearConstraint(matrix,3,np.inf)]
    bounds = Bounds(0,3)
    if moves is not None:
        # Keep all five angles. Group visits at each center so each active
        # center beyond the first at an angle incurs one repositioning.
        eye = np.eye(n)
        directions = np.repeat(np.eye(5),width,axis=1)
        constraints = [
            LinearConstraint(np.pad(matrix,((0,0),(0,n))),3,np.inf),
            LinearConstraint(np.hstack((eye,-3*eye)),-np.inf,0),
            LinearConstraint(np.hstack((eye,-eye)),0,np.inf),
            LinearConstraint(np.hstack((directions,np.zeros_like(directions))),1,np.inf),
            LinearConstraint(np.r_[np.zeros(n),np.ones(n)],0,5+moves)]
        bounds = Bounds(0,np.r_[3*np.ones(n),np.ones(n)])
        objective = np.r_[(n+1)*np.ones(n),np.ones(n)]
    solution = milp(objective,integrality=1,bounds=bounds,constraints=constraints,
                    options={"time_limit":10,"mip_rel_gap":0.})
    if solution.status==2:
        return dict(radius_deg=radius,status="infeasible")
    if not solution.success:
        raise ValueError(solution.message)
    counts = np.rint(solution.x[:n]).astype(int)
    totals = (minima*counts).reshape(len(names),5,width).sum(axis=2)
    if not all(protected_by_votes(row,2) for row in totals):
        raise ValueError("Rounded solution lost coverage")
    return dict(radius_deg=radius,status="optimal",offsets_um=list(offsets),
                visits=int(counts.sum()),counts=counts.reshape(5,width).tolist(),
                directional_totals=dict(zip(names,totals.tolist())))


def move_study(fields,angles):
    cases = []
    for pitch in (1000,250):
        offsets = tuple(range(-1000,1001,pitch))
        for cap in range(4):
            row = split_fields(fields,angles,5,offsets=offsets,moves=cap)
            if row["status"]=="optimal":
                row["moves"] = int(np.count_nonzero(row["counts"]))-5
            cases.append(dict(pitch_um=pitch,move_cap=cap,**row))
    return cases


def study(root,step=5,drift=False,schedule=False,split=False,moves=False):
    data = Path("docs/physical_ai")
    raw = (data/"workcell-web-400-diagonal.json").read_bytes()
    prior = json.loads(raw)
    base = (data/"workcell-web-400-mirror.json").read_bytes()
    if hashlib.sha256(base).hexdigest()!=prior["mirror_sha256"]:
        raise ValueError("Changed cardinal control")
    cardinal = {r["name"]:r["paired"] for r in json.loads(base)["rows"]}
    scenes = []
    for name in ("workcell.glb","decoded.glb"):
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=prior["sha256"][name]:
            raise ValueError("Changed workcell")
        scenes.append([(m.metadata["name"],m) for m in trimesh.load_scene(path,process=False).dump()])
    plan = prior["plan"]["best"]
    angle = plan["angles_deg"][-1]
    reference = {r["name"]:r["diagonal"][prior["angles_deg"].index(angle)] for r in prior["rows"]}
    relative,outliers = inspect_direction(scenes,prior,angle,reference,step)
    if schedule or split or moves:
        fields = [inspect_direction(scenes,prior,a,{k:v[i] for k,v in cardinal.items()},step)
                  for i,a in enumerate(plan["angles_deg"][:-1])]
        fields.append((relative,outliers))
        if moves:
            return dict(control_sha256=hashlib.sha256(raw).hexdigest(),step_um=step,side_um=4500,
                        drift_um=200,angles_deg=plan["angles_deg"],cases=move_study(fields,plan["angles_deg"]))
        if split:
            return dict(control_sha256=hashlib.sha256(raw).hexdigest(),step_um=step,side_um=4500,
                        drift_um=200,angles_deg=plan["angles_deg"],
                        cases=[split_fields(fields,plan["angles_deg"],r) for r in (0,2,5)])
        return dict(control_sha256=hashlib.sha256(raw).hexdigest(),step_um=step,side_um=4500,
                    plan=plan,cases=[schedule_bound(fields,plan["counts"],roll,radius)
                                    for roll,radius in ((45,0),(67.5,0),(67.5,2),(67.5,5))])

    required = {}
    for name in outliers:
        fixed = [n*v for n,v in zip(plan["counts"][:-1],cardinal[name],strict=True)]
        required[name] = next(k for k in range(9) if protected_by_votes(fixed+[plan["counts"][-1]*k],2))
    cases = []
    for roll,radius in ((45,0),(67.5,0),(67.5,2),(67.5,5)):
        if drift:
            cases.append(drift_bound(relative,roll,radius,outliers,required))
            continue
        widths = field_widths(relative,roll,radius)
        visible = widths<=4500
        needed = {}
        for name,hits in outliers.items():
            k = required[name]
            # For every shift retain the k easiest reliable spots to fit.
            needed[name] = float(np.sort(np.where(hits,widths,np.inf),axis=1)[:,k-1].max()) if k else 0.
        threshold = max(needed.values())
        if not np.isfinite(threshold):
            raise ValueError("Unclipped plan fails")
        missing = [name for name,v in needed.items() if v>4500]
        cases.append(dict(roll_deg=roll,radius_deg=radius,full_side_um=round(float(widths.max()),6),
                          confirmation_side_um=round(threshold,6),limiting_ids=[k for k,v in needed.items() if v==threshold],
                          minimum_visible=int(visible.sum(axis=1).min()),protected=len(outliers)-len(missing),
                          unconfirmed=missing))
    return dict(control_sha256=hashlib.sha256(raw).hexdigest(),step_um=step,side_um=4500,
                angle_deg=angle,cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=float,choices=(2.5,5),default=5)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--moves",action="store_true",help="Limit center changes within the five inspection directions")
    mode.add_argument("--split",action="store_true",help="Fit alternate field centers for all five directions")
    mode.add_argument("--schedule",action="store_true",help="Apply centering and roll errors at all five directions")
    mode.add_argument("--drift",action="store_true",help="Bound fifth field centering error per world axis")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),**vars(parser.parse_args())),indent=2))
