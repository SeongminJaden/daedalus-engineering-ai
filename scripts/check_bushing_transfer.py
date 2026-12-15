"""Transfer the four intact inspection sites to all job 400 bushings."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import trimesh

from scripts.check_hinge_scan import spot_average
from scripts.measure_roller_visibility import first_hits


def ray_heights(meshes, name, center, offsets, step):
    # Include the ±50 µm shift and 40 µm half spot around each fixed site.
    axis = np.arange(-90,90+step,step)
    grid = np.array([(x,z) for x in axis for z in axis])
    x,z = (center+(grid[:,None,:]+offsets)*1e-6).transpose(2,0,1)
    lo,hi = [x.min(),z.min()],[x.max(),z.max()]
    parts = []
    for label,mesh in meshes:
        bounds = mesh.bounds[:,[0,2]]
        if np.any(bounds[0]>hi) or np.any(bounds[1]<lo):
            continue
        tri = mesh.triangles
        uv = tri[:,:,[0,2]]
        keep = ((uv.min(axis=1)<=hi) & (uv.max(axis=1)>=lo)).all(axis=1)
        parts.append((label,SimpleNamespace(triangles=tri[keep])))
    depth,owners = first_hits(parts,1,1,x,z)
    if not (owners==name).all():
        raise ValueError(f"Unexpected first hit at {name}")
    return ((depth-.787)*1000).reshape(len(axis),len(axis),len(offsets))


def read_spots(meshes, name, center, offsets, step, dense=False):
    field = ray_heights(meshes,name,center,offsets,step)
    averaged = spot_average(field,int(40/step))
    if dense:
        return averaged.reshape(-1,len(offsets))
    stride = int(5/step)
    return averaged[::stride,::stride].reshape(441,len(offsets))


def subset_minima(outliers):
    """Worst count for each subset of four readings sharing one registration."""
    choices = (np.arange(16)[:,None] >> np.arange(4)) & 1
    return (outliers @ choices.T).min(axis=0)


def optimize(tables, held_out=None):
    """Exhaust all subsets of 16 readings, allowing independent shifts by visit."""
    ids = np.arange(65536)
    masks = (ids[:,None] >> (4*np.arange(4))) & 15
    costs = np.array([i.bit_count() for i in range(16)])[masks].sum(axis=1)
    def coverage(parts):
        counts = np.zeros((len(ids),3),dtype=int)
        for table in parts:
            reliable = np.asarray(table)[np.arange(4),masks].sum(axis=1)
            counts += reliable[:,None]>np.arange(3)
        return counts

    counts = coverage(tables)
    test = coverage(held_out) if held_out is not None else None
    rows = []
    for cost in range(17):
        possible = np.flatnonzero(costs==cost)
        best = max(possible,key=lambda i:tuple(counts[i,::-1]))
        rows.append(dict(readings=cost,covered=counts[best].tolist(),
                         sites_by_turn=[[j for j in range(4) if mask & (1<<j)] for mask in masks[best]],
                         preserves_all=int((counts[possible]==counts[-1]).all(axis=1).sum())))
        if held_out is not None:
            ties = possible[(counts[possible]==counts[best]).all(axis=1)]
            rows[-1].update(held_out=test[best].tolist(),tied_plans=len(ties),
                            min_two_loss=int(test[ties,2].min()),max_two_loss=int(test[ties,2].max()))
    return rows


def individual_plan(table):
    """Minimize readings for this known part, then visits, retaining all three verdicts."""
    target = min(3,sum(v[-1] for v in table))
    # Dynamic program over four visits and 0, 1, 2 or at least 3 reliable outliers.
    states = {0:(0,0,[])}
    for visit in table:
        updated = {}
        for count,(cost,stops,plan) in states.items():
            for mask,minimum in enumerate(visit):
                total = min(target,count+int(minimum))
                choice = (cost+mask.bit_count(),stops+int(mask!=0),plan+[mask])
                if total not in updated or choice<updated[total]:
                    updated[total] = choice
        states = updated
    cost,stops,plan = states[target]
    return dict(readings=cost,visits=stops,required_outliers=int(target),masks=plan)


def quarter_turns(scenes, name, axis, offsets, step, bound, limit, tables=None):
    """Independent registration at each visit, with a shared total dropout budget."""
    local = np.array([.017005,-.001985])
    visits,table = [],[]
    for _ in range(4):
        source,export = [read_spots(scene,name,axis+local,offsets,step) for scene in scenes]
        if (np.abs(source)+bound>limit).any():
            raise ValueError(f"Source outside height gate at {name}")
        bad = np.abs(export)-bound>limit
        visits.append(int(bad.sum(axis=1).min()))
        if tables is not None:
            table.append(subset_minima(bad))
        local = local[::-1]*[-1,1]
        offsets = offsets[:,::-1]*[-1,1]
    if tables is not None:
        tables.append(table)
    return dict(name=name,minimum_outliers=visits,total=sum(visits))


def mirrored_offsets(offsets):
    return np.vstack((offsets,offsets*[1,-1]+[0,3970]))


def window_masks(offsets, widths=False, continuous=False, pitch=5, center=(-1000,1985), drift=0):
    """Full 80 µm spots inside a 4.5 mm field for each shift used by read_spots."""
    axis = np.arange(-50,50+pitch,pitch)
    shifts = np.array([(x,z) for x in axis for z in axis])
    relative = mirrored_offsets(offsets)-center
    masks = []
    for _ in range(4):
        centers = relative[None,:,:]+shifts[:,None,:]
        turn = {}
        if continuous:
            # Bound each spot over all rolls before choosing the useful spot.
            # Both field axes and the error interval are symmetric about 45 degrees.
            a,b = np.sort(np.abs(centers)+40+drift,axis=2).transpose(2,0,1)[::-1]
            for radius in (2,5):
                theta = np.maximum(np.deg2rad(45-radius),np.arctan2(b,a))
                turn[45+radius] = 2*(a*np.cos(theta)+b*np.sin(theta))
        for angle in (() if continuous else (40,43,44,45,46,47,50)):
            c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
            projected = centers @ np.array([[c,-s],[s,c]])
            side = 2*(np.abs(projected).max(axis=2)+40*(c+s))
            turn[angle] = side if widths else side<=4500
        masks.append(turn)
        relative = relative[:,::-1]*[-1,1]
    return masks


def refit_window(result,radii=(0,1,2,5)):
    from scripts.check_three_visits import recovery

    cases = []
    for radius in radii:
        angles = sorted(a for a in result["rows"][0]["visible"] if abs(a-45)<=radius)
        # Allow the roll to change independently between mirrored passes.
        rows = [dict(r,paired=[min(r["visible"][a][i] for a in angles) for i in range(4)])
                for r in result["rows"]]
        plans = [recovery(rows,b,clipped=True) for b in range(4)]
        for plan in plans:
            lost = []
            for r in rows:
                if sum(r["minimum_outliers"])<=2:
                    continue
                hits = sum(stop[key]*r[field][stop["angle_deg"]//90] for stop in plan["schedule"]
                           for key,field in (("four_site","minimum_outliers"),("eight_site","paired")))
                if hits<=2:
                    lost.append(r["name"])
            plan["lost"] = lost
            assert len(lost)+plan["retained"]==plan["baseline"]
        cases.append(dict(roll_deg=angles,plans=plans))
    return dict(sha256=result["sha256"],step_um=result["step_um"],cases=cases)


def window_report(result, masks):
    path = Path("docs/physical_ai/workcell-web-400-probe-roll.json")
    raw = path.read_bytes()
    reference = json.loads(raw)
    if result["sha256"]!=reference["sha256"]:
        raise ValueError("Schedule input mismatch")
    targets = [r for r in result["rows"] if sum(r["minimum_outliers"])>2]
    cases = []
    for angle,mask in masks[0].items():
        plans = []
        for plan in reference["plans"]:
            missed = []
            for row in targets:
                hits = 0
                for stop in plan["schedule"]:
                    i = stop["angle_deg"]//90
                    hits += stop["four_site"]*row["minimum_outliers"][i]
                    hits += stop["eight_site"]*row["visible"][angle][i]
                if hits<=2:
                    missed.append(row["name"])
            plans.append(dict(blocked_deg=plan["blocked_deg"],retained=len(targets)-len(missed),lost=missed))
        cases.append(dict(roll_deg=angle,complete_shifts=int(mask.all(axis=1).sum()),
                          minimum_sites=int(mask.sum(axis=1).min()),plans=plans))
    return dict(sha256=result["sha256"],schedule_sha256=hashlib.sha256(raw).hexdigest(),
                step_um=result["step_um"],baseline=len(targets),cases=cases)


def resize_window(result, widths):
    import math
    cases = []
    for radius in (2,5):
        angles = [a for a in widths[0] if abs(a-45)<=radius]
        requirements = []
        for row in result["rows"]:
            singles = row["minimum_outliers"]
            if sum(singles)<=2:
                continue
            for blocked in range(4):
                if sum(singles)>singles[blocked]:
                    continue
                # Three repeats suffice once one reliable spot survives every shift and roll.
                candidates = {}
                for i,bad in enumerate(row["bad"]):
                    if i!=blocked:
                        candidates[i] = max(np.where(bad,widths[i][a],np.inf).min(axis=1).max() for a in angles)
                best = min(candidates,key=candidates.get)
                requirements.append(dict(name=row["name"],blocked_deg=90*blocked,repeat_deg=90*best,
                                         side_um=math.ceil(candidates[best])))
        side = max(4500,max(r["side_um"] for r in requirements))
        rows = [dict(r,visible={a:[int((bad & (widths[i][a]<=side)).sum(axis=1).min())
                                    for i,bad in enumerate(r["bad"])] for a in angles})
                for r in result["rows"]]
        plans = refit_window(dict(result,rows=rows),[radius])["cases"][0]["plans"]
        assert all(not p["lost"] for p in plans)
        cases.append(dict(roll_deg=angles,minimum_side_um=side,requirements=requirements,plans=plans))
    return dict(sha256=result["sha256"],step_um=result["step_um"],cases=cases)


def continuous_window(result, offsets):
    bounded = resize_window(result,window_masks(offsets,continuous=True))
    reference = Path("docs/physical_ai/workcell-web-400-resize.json").read_bytes()
    prior = json.loads(reference)
    if prior["sha256"]!=result["sha256"]:
        raise ValueError("Changed field sizing inputs")
    for case,control in zip(bounded["cases"],prior["cases"],strict=True):
        radius = max(case.pop("roll_deg"))-45
        if max(control["roll_deg"])!=45+radius:
            raise ValueError("Unexpected sampled range")
        case["interval_deg"] = [45-radius,45+radius]
        case["sufficient_side_um"] = case.pop("minimum_side_um")
        case["sampled_lower_bound_um"] = control["minimum_side_um"]
    bounded["reference_sha256"] = hashlib.sha256(reference).hexdigest()
    return bounded


def retained_ids(rows, plan, widths, angle, width):
    retained = set()
    for row in rows:
        count = 0
        for stop in plan["schedule"]:
            i = stop["angle_deg"]//90
            bad = row["bad"][i]
            count += stop["four_site"]*int(bad[:,:4].sum(axis=1).min())
            count += stop["eight_site"]*int((bad & (widths[i][angle]<=width)).sum(axis=1).min())
        if count>2:
            retained.add(row["name"])
    return retained

def centering_margin(rows, offsets, baseline, prior, raw, expand=False, beyond=False):
    source = Path("docs/physical_ai/workcell-web-400-recenter.json").read_bytes()
    control = json.loads(source)
    if control["reference_sha256"]!=hashlib.sha256(raw).hexdigest() or sorted(baseline)!=control["baseline"]:
        raise ValueError("Center search does not match frozen schedules")
    targets = [r for r in rows if r["name"] in baseline]
    def failures(dx,dz,drift):
        widths = window_masks(offsets,continuous=True,pitch=2.5,center=(-1000+dx,1985+dz),drift=drift)
        lost = []
        for case in prior["cases"]:
            for plan in case["plans"]:
                seen = retained_ids(targets,plan,widths,case["interval_deg"][1],case["sufficient_side_um"])
                if seen!=baseline:
                    lost.append(dict(interval_deg=case["interval_deg"],blocked_deg=plan["blocked_deg"],
                                     missing=sorted(baseline-seen)))
        return lost
    if beyond:
        # Continue from the best archived center along X, with cross-axis controls.
        archive = Path("docs/physical_ai/workcell-web-400-expanded.json").read_bytes()
        previous = json.loads(archive)
        if previous["reference_sha256"]!=control["reference_sha256"]:
            raise ValueError("Changed roll schedules")
        start = previous["improvements"][-1]
        best = start
        evaluated = {}
        def probe(x,z):
            nonlocal best
            if (x,z) in evaluated:
                return
            evaluated[x,z] = None
            low = best["margin_um"]+1
            if failures(x,z,low):
                return
            high = 5000
            while high-low>1:
                mid = (low+high)//2
                if failures(x,z,mid):
                    high = mid
                else:
                    low = mid
            best = dict(dx_um=x,dz_um=z,margin_um=low)
        for x in range(500,1501,50):
            for z in range(-500,501,50):
                probe(x,z)
        cx,cz = best["dx_um"],best["dz_um"]
        for x in range(cx-50,cx+51,5):
            for z in range(cz-50,cz+51,5):
                probe(x,z)
        return dict(sha256=prior["sha256"],archive_sha256=hashlib.sha256(archive).hexdigest(),
                    tested=len(evaluated),start=start,coarse_center_um=[cx,cz],best=best,
                    next_step_losses=failures(best["dx_um"],best["dz_um"],best["margin_um"]+1))
    if expand:
        # Visit nearer offsets first. A center must strictly improve the incumbent.
        candidates = sorted({(x,z) for pitch in (5,50)
                             for x in range(-10*pitch,11*pitch,pitch)
                             for z in range(-10*pitch,11*pitch,pitch)},
                            key=lambda v:(v[0]**2+v[1]**2,v))
        records = []
        margin = -1
        for dx,dz in candidates:
            if failures(dx,dz,margin+1):
                continue
            low,high = margin+1,5000
            while high-low>1:
                mid = (low+high)//2
                if failures(dx,dz,mid):
                    high = mid
                else:
                    low = mid
            margin = low
            records.append(dict(dx_um=dx,dz_um=dz,margin_um=margin))
        best = records[-1]
        return dict(sha256=prior["sha256"],reference_sha256=hashlib.sha256(raw).hexdigest(),
                    tested=len(candidates),improvements=records,
                    next_step_losses=failures(best["dx_um"],best["dz_um"],margin+1))
    trials = []
    for dx,dz in control["passing_offsets_um"]:
        for drift in range(11):
            if failures(dx,dz,drift):
                if drift==0:
                    raise ValueError("Original center failed")
                break
        else:
            raise ValueError("Increase the drift search range")
        trials.append(dict(dx_um=dx,dz_um=dz,margin_um=drift-1))
    best = min(trials,key=lambda t:(-t["margin_um"],t["dx_um"]**2+t["dz_um"]**2))
    return dict(sha256=prior["sha256"],control_sha256=hashlib.sha256(source).hexdigest(),
                best=best,next_step_losses=failures(best["dx_um"],best["dz_um"],best["margin_um"]+1),
                trials=trials)


def lost_pass_plan(parts,baseline,plan,retry=False):
    """Drop one whole visit per part before charging two individual losses."""
    from itertools import product

    angles = [s["angle_deg"]//90 for s in plan["schedule"]]
    targets = [r for r in parts if r["name"] in baseline]
    hits = np.array([[r[key][i] for i in angles for key in ("minimum_outliers","paired")]
                     for r in targets])
    def retained(counts):
        worst = np.where(counts[:,None,:]>0,hits,0).max(axis=2)
        return (counts @ hits.T-worst>2).sum(axis=1)

    original = np.array([[s[k] for s in plan["schedule"] for k in ("four_site","eight_site")]])
    if retry:
        # The missing exposure is identified before leaving its pose.
        total = original[0] @ hits.T
        if not (total>2).all():
            raise ValueError("Cannot restore a guarantee absent from the baseline")
        actions = []
        for j in np.flatnonzero(original[0]):
            remaining = total-hits[:,j]
            choices = [k for k in (2*(j//2),2*(j//2)+1) if (remaining+hits[:,k]>2).all()]
            repeat = 0 if (remaining>2).all() else (4,8)[choices[0]%2]
            actions.append(dict(angle_deg=90*angles[j//2],lost_sites=(4,8)[j%2],
                                occurrences=int(original[0,j]),retained_before_retry=int((remaining>2).sum()),
                                retry_sites=repeat))
        fixed = lost_pass_plan(parts,baseline,plan)
        return dict(blocked_deg=plan["blocked_deg"],normal_readings=plan["readings"],
                    worst_attempted_readings=plan["readings"]+max(a["retry_sites"] for a in actions),
                    fixed_readings=fixed["readings"],baseline=len(targets),actions=actions)
    # Four copies of any useful pattern leave at least three after one lost pass.
    pairs = [(n,m) for n in range(5) for m in range(5) if n+m]
    options = np.array(list(product(pairs,repeat=len(angles)))).reshape(-1,2*len(angles))
    scores = retained(options)
    costs = options @ np.tile([4,8],len(angles))
    visits = options.sum(axis=1)
    best = np.lexsort((visits,costs,-scores))[0]
    schedule = [dict(angle_deg=90*i,four_site=int(n),eight_site=int(m))
                for i,(n,m) in zip(angles,options[best].reshape(-1,2))]
    return dict(blocked_deg=plan["blocked_deg"],original_readings=plan["readings"],
                original_retained=int(retained(original)[0]),retained=int(scores[best]),
                readings=int(costs[best]),visits=int(visits[best]),schedule=schedule,
                best_cheaper=int(scores[costs<costs[best]].max(initial=0)))


def trimmed_plans(rows, offsets, baseline, prior, raw, outage=False, retry=False):
    from scripts.check_three_visits import recovery

    source = Path("docs/physical_ai/workcell-web-400-beyond.json").read_bytes()
    archive = json.loads(source)
    if archive["sha256"]!=prior["sha256"]:
        raise ValueError("Changed center search inputs")
    best = archive["best"]
    center = [-1000+best["dx_um"],1985+best["dz_um"]]
    widths = window_masks(offsets,continuous=True,pitch=2.5,center=center,drift=best["margin_um"])
    cases = []
    for case in prior["cases"]:
        angle = case["interval_deg"][1]
        side = case["sufficient_side_um"]
        parts = [dict(name=r["name"],minimum_outliers=[int(b[:,:4].sum(axis=1).min()) for b in r["bad"]],
                      paired=[int((b & (widths[i][angle]<=side)).sum(axis=1).min())
                              for i,b in enumerate(r["bad"])]) for r in rows]
        plans = []
        for frozen in case["plans"]:
            plan = recovery(parts,frozen["blocked_deg"]//90,clipped=True,target_ids=baseline)
            for check in (frozen,plan):
                if not baseline<=retained_ids(rows,check,widths,angle,side):
                    raise ValueError("Schedule dropped a baseline ID")
            if outage or retry:
                plans.append(lost_pass_plan(parts,baseline,plan,retry))
            else:
                plans.append(dict(**plan,previous_readings=frozen["readings"],previous_visits=frozen["visits"]))
        cases.append(dict(interval_deg=case["interval_deg"],side_um=side,plans=plans))
    return dict(sha256=prior["sha256"],schedule_sha256=hashlib.sha256(raw).hexdigest(),
                center_sha256=hashlib.sha256(source).hexdigest(),center_um=center,
                drift_um=best["margin_um"],cases=cases)


def dense_replay(result, offsets, recenter=False, margin=False, expand=False, beyond=False, trim=False, outage=False, retry=False):
    raw = Path("docs/physical_ai/workcell-web-400-continuous.json").read_bytes()
    prior = json.loads(raw)
    if result["sha256"]!=prior["sha256"]:
        raise ValueError("Changed workcell")
    widths = window_masks(offsets,continuous=True,pitch=2.5)
    rows = result["rows"]
    baseline = {r["name"] for r in rows if sum(r["minimum_outliers"])>2}
    if trim or outage or retry:
        return trimmed_plans(rows,offsets,baseline,prior,raw,outage,retry)
    if margin or expand or beyond:
        return centering_margin(rows,offsets,baseline,prior,raw,expand,beyond)
    if recenter:
        targets = [r for r in rows if r["name"] in baseline]
        trials = []
        for dx in range(-5,6):
            for dz in range(-5,6):
                center = [-1000+dx,1985+dz]
                shifted = window_masks(offsets,continuous=True,pitch=2.5,center=center)
                lost = []
                for case in prior["cases"]:
                    for plan in case["plans"]:
                        seen = retained_ids(targets,plan,shifted,case["interval_deg"][1],case["sufficient_side_um"])
                        if seen!=baseline:
                            lost.append(dict(interval_deg=case["interval_deg"],blocked_deg=plan["blocked_deg"],
                                             missing=sorted(baseline-seen)))
                trials.append(dict(dx_um=dx,dz_um=dz,lost=lost))
        passed = [t for t in trials if not t["lost"]]
        best = min(passed,key=lambda t:t["dx_um"]**2+t["dz_um"]**2,default=None)
        return dict(sha256=result["sha256"],reference_sha256=hashlib.sha256(raw).hexdigest(),
                    registration_count=41**2,baseline=sorted(baseline),tested=len(trials),nearest=best,
                    passing_offsets_um=[[t["dx_um"],t["dz_um"]] for t in passed],
                    unshifted=next(t for t in trials if t["dx_um"]==t["dz_um"]==0))
    cases = []
    for case in prior["cases"]:
        angle = case["interval_deg"][1]
        side = case["sufficient_side_um"]
        plans = []
        for plan in case["plans"]:
            def retained_at(width):
                return retained_ids(rows,plan,widths,angle,width)

            retained = retained_at(side)
            low,high = side,int(np.ceil(max(turn[angle].max() for turn in widths)))
            if not baseline<=retained_at(high):
                high = None
            else:
                while low<high:
                    mid = (low+high)//2
                    if baseline<=retained_at(mid):
                        high = mid
                    else:
                        low = mid+1
            plans.append(dict(blocked_deg=plan["blocked_deg"],retained=len(retained & baseline),
                              lost=sorted(baseline-retained),additional=sorted(retained-baseline),
                              restored_side_um=high))
        cases.append(dict(interval_deg=case["interval_deg"],side_um=side,plans=plans))
    return dict(sha256=result["sha256"],reference_sha256=hashlib.sha256(raw).hexdigest(),
                step_um=result["step_um"],registration_count=41**2,baseline=sorted(baseline),cases=cases)


def mirrored_visits(scenes, name, axis, offsets, step, bound, limit, masks=None, resize=False, dense=False):
    """Probe reflected sites in one visit, sharing the XZ registration shift."""
    local = np.array([.017005,-.001985])
    pattern = mirrored_offsets(offsets)
    original,paired = [],[]
    visible = {}
    samples = []
    for i in range(4):
        source,export = [read_spots(scene,name,axis+local,pattern,step,dense=dense) for scene in scenes]
        if (np.abs(source)+bound>limit).any():
            raise ValueError(f"Source outside height gate at {name}")
        bad = np.abs(export)-bound>limit
        control = bad.reshape(41,41,8)[::2,::2].reshape(-1,8) if dense else bad
        original.append(int(control[:,:4].sum(axis=1).min()))
        paired.append(int(bad.sum(axis=1).min()))
        if resize:
            samples.append(bad)
        if masks is not None:
            for angle,mask in masks[i].items():
                visible.setdefault(angle,[]).append(int((bad & mask).sum(axis=1).min()))
        local = local[::-1]*[-1,1]
        pattern = pattern[:,::-1]*[-1,1]
    if masks is not None and visible[45]!=paired:
        raise ValueError("Nominal roll dropped sites")
    if resize:
        return dict(name=name,minimum_outliers=original,bad=samples)
    return dict(name=name,minimum_outliers=original,paired=paired,**({"visible":visible} if masks is not None else {}),
                opposite_totals=[paired[0]+paired[2],paired[1]+paired[3]])


DIAGONALS = [22.5*i for i in range(16) if i%4]


def diagonal_plan(rows,targets):
    """Add one angle to four cardinal directions, using eight sites per visit."""
    from itertools import product
    from scripts.check_probe_order import protected_by_votes

    counts = list(product(range(4),repeat=5))
    coverage = []
    plans = []
    for i,angle in enumerate(DIAGONALS):
        values = [targets[r["name"]]+[r["diagonal"][i]] for r in rows]
        possible = sum(sum(v>0 for v in hits)>=3 for hits in values)
        coverage.append(possible)
        if possible<len(rows):
            continue
        for n in counts:
            if all(protected_by_votes([v*k for v,k in zip(hits,n)],2) for hits in values):
                plans.append((sum(n),angle,n))
    best = None
    if plans:
        visits,angle,n = min(plans)
        best = dict(angles_deg=[0,90,180,270,angle],counts=list(n),readings=8*visits)
    return dict(recoverable_by_angle=coverage,best=best)


def diagonal_visits(scenes,name,axis,offsets,step,bound,limit):
    # Rotate site centers only. The spot footprint and placement grid stay world aligned.
    local = mirrored_offsets(offsets)+[17005,-1985]
    hits = []
    for angle in DIAGONALS:
        c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
        points = local @ np.array([[c,s],[-s,c]])
        source,export = [read_spots(scene,name,axis,points,step) for scene in scenes]
        if (np.abs(source)+bound>limit).any():
            raise ValueError(f"Diagonal source outside height gate at {name}")
        hits.append(int((np.abs(export)-bound>limit).sum(axis=1).min()))
    return dict(name=name,diagonal=hits)


def study(root, step=5, turns=False, subsets=False, holdout=False, mirror=False, window=False, refit=False, resize=False, continuous=False, dense=False, recenter=False, margin=False, expand=False, beyond=False, trim=False, outage=False, retry=False, diagonal=False):
    dense = dense or recenter or margin or expand or beyond or trim or outage or retry
    if dense:
        step = 2.5
    resize = resize or continuous or dense
    window = window or refit
    mirror = mirror or window or resize
    subsets = subsets or holdout
    turns = turns or subsets
    tables = [] if subsets else None
    prior = json.loads(Path("docs/physical_ai/hinge-web-413-flat.json").read_text())
    chosen = next(r for r in prior["rows"] if r["strip_width_um"]==450 and r["step_um"]==step)
    offsets = np.array(prior["offsets_um"])[chosen["indices"]]
    masks = window_masks(offsets) if window else None
    hashes,scenes = {},[]
    for filename in ("workcell.glb","decoded.glb"):
        path = root/filename
        hashes[filename] = hashlib.sha256(path.read_bytes()).hexdigest()
        if hashes[filename]!=prior["sha256"][filename]:
            raise ValueError("Changed workcell")
        scenes.append([(m.metadata["name"],m) for m in trimesh.load_scene(path,process=False).dump()])
    if diagonal:
        raw = Path("docs/physical_ai/workcell-web-400-mirror.json").read_bytes()
        control = json.loads(raw)
        if control["sha256"]!=hashes or control["offsets_um"]!=offsets.tolist():
            raise ValueError("Mirrored control changed")
        targets = {r["name"]:r["paired"] for r in control["rows"] if sum(r["minimum_outliers"])>2}
    rows = []
    for tray,x in enumerate((.06,.33,.60,.87)):
        for j in range(9):
            name = f"bushing-{tray}-{j}"
            axis = np.array([x+(j%3-1)*.07,-.62-(j//3-1)*.07])
            if diagonal:
                if name in targets:
                    rows.append(diagonal_visits(scenes,name,axis,offsets,step,prior["depth_bound_mm"],chosen["height_gate_mm"]))
                continue
            if mirror:
                rows.append(mirrored_visits(scenes,name,axis,offsets,step,prior["depth_bound_mm"],chosen["height_gate_mm"],masks,resize,dense))
                continue
            if turns:
                rows.append(quarter_turns(scenes,name,axis,offsets,step,prior["depth_bound_mm"],chosen["height_gate_mm"],tables))
                continue
            center = axis+[.017005,-.001985]
            source,export = [read_spots(scene,name,center,offsets,step) for scene in scenes]
            bound = prior["depth_bound_mm"]
            limit = chosen["height_gate_mm"]
            passed = (np.abs(source)+bound<=limit).all(axis=1)
            outliers = (np.abs(export)-bound>limit).sum(axis=1)
            rows.append(dict(name=name,source_passes=int(passed.sum()),min_outliers=int(outliers.min()),
                             protected_pairs=[int(passed.sum())*int((outliers>k).sum()) for k in range(3)]))
    result = dict(sha256=hashes,step_um=step,offsets_um=offsets.tolist(),rows=rows)
    if diagonal:
        if len(rows)!=len(targets) or not rows:
            raise ValueError("Incomplete diagonal control")
        result.update(mirror_sha256=hashlib.sha256(raw).hexdigest(),angles_deg=DIAGONALS,
                      depth_bound_mm=prior["depth_bound_mm"],height_gate_mm=chosen["height_gate_mm"],
                      plan=diagonal_plan(rows,targets))
        return result
    if mirror:
        reference = json.loads(Path("docs/physical_ai/workcell-web-400-quarter-turns.json").read_text())
        if any(a["name"]!=b["name"] or a["minimum_outliers"]!=b["minimum_outliers"]
               for a,b in zip(rows,reference["rows"],strict=True)):
            raise ValueError("Original four-site control changed")
        if dense:
            return dense_replay(result,offsets,recenter,margin,expand,beyond,trim,outage,retry)
        if continuous:
            return continuous_window(result,offsets)
        if resize:
            return resize_window(result,window_masks(offsets,widths=True))
        if refit:
            return refit_window(result)
        if window:
            return window_report(result,masks)
        result.update(opposite_angles_deg=[[0,180],[90,270]],depth_bound_mm=prior["depth_bound_mm"],
                      height_gate_mm=chosen["height_gate_mm"],reflected_offsets_um=(offsets*[1,-1]+[0,3970]).tolist())
        return result
    if turns:
        baseline = json.loads(Path("docs/physical_ai/workcell-web-400-flat-transfer.json").read_text())
        expected = {r["name"]:r["min_outliers"] for r in baseline["rows"]}
        if any(r["minimum_outliers"][0]!=expected[r["name"]] for r in rows):
            raise ValueError("First visit disagrees with archived probe")
        result.update(angles_deg=[0,90,180,270],depth_bound_mm=prior["depth_bound_mm"],
                      height_gate_mm=chosen["height_gate_mm"])
    if subsets:
        archived = json.loads(Path("docs/physical_ai/workcell-web-400-quarter-turns.json").read_text())
        if rows!=archived["rows"]:
            raise ValueError("Changed four-visit control")
        result["frontier"] = optimize(tables)
        if holdout:
            result["folds"] = []
            for tray in range(4):
                start = 9*tray
                plans = optimize(tables[:start]+tables[start+9:],tables[start:start+9])
                result["folds"].append(dict(held_out_tray=tray,plans=plans))
            return result
        result["individual"] = {r["name"]:individual_plan(t) for r,t in zip(rows,tables)}
    return result


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=float,choices=(2.5,5),default=5)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--diagonal",action="store_true",help="Rotate mirrored sites to intermediate azimuths")
    mode.add_argument("--holdout",action="store_true",help="Fit on three trays and score the fourth")
    mode.add_argument("--retry",action="store_true",help="Select a same-pose retry after one flagged exposure loss")
    mode.add_argument("--outage",action="store_true",help="Protect against one missing visit and two additional lost readings")
    mode.add_argument("--trim",action="store_true",help="Minimize readings at the refined center under bounded drift")
    mode.add_argument("--beyond",action="store_true",help="Extend the X search and refine around the leading center")
    mode.add_argument("--expand",action="store_true",help="Search a wider grid of field centers for maximum drift tolerance")
    mode.add_argument("--margin",action="store_true",help="Bound independent centering drift at each passing offset")
    mode.add_argument("--recenter",action="store_true",help="Shift only the mirrored window on the dense registration grid")
    mode.add_argument("--dense",action="store_true",help="Replay fixed schedules on 41 by 41 registration shifts")
    mode.add_argument("--continuous",action="store_true",help="Bound every roll within two and five degrees of 45")
    mode.add_argument("--resize",action="store_true",help="Size the square field for full recovery from 4500 um upward")
    mode.add_argument("--refit",action="store_true",help="Fit shared schedules across sampled roll errors")
    mode.add_argument("--window",action="store_true",help="Discard incomplete mirrored spots at each roll and registration")
    mode.add_argument("--mirror",action="store_true",help="Compare two opposed eight-site visits")
    mode.add_argument("--subsets",action="store_true",help="Minimize readings while preserving all coverage levels")
    mode.add_argument("--turns",action="store_true",help="Rotate the same four sites around each bushing")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),**vars(parser.parse_args())),indent=2))
