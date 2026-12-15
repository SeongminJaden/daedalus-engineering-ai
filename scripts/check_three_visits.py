"""Compare three visits at the same sixteen-reading budget on archived job 400."""
import argparse
import hashlib
from itertools import permutations, product
import json
import math
from pathlib import Path


def scores(parts, pair, skip):
    if pair==skip:
        raise ValueError("The mirrored visit cannot be omitted")
    def minimum(row):
        singles = row["minimum_outliers"]
        return sum(singles)-singles[pair]-singles[skip]+row["paired"][pair]
    totals = [minimum(row) for row in parts]
    return [sum(n>loss for n in totals) for loss in range(3)]


def choose(parts):
    # Maximize two-loss coverage first. Resolve ties by angle order.
    return max(permutations(range(4),2),key=lambda p:scores(parts,*p)[::-1])


def recovery(parts, blocked, wide_angles=range(4), clipped=False, target_ids=None):
    """Minimize readings for the original two-loss IDs, then minimize visits."""
    angles = [i for i in range(4) if i!=blocked]
    targets = [r for r in parts if (sum(r["minimum_outliers"])>2 if target_ids is None else r["name"] in target_ids)]
    # A clipped eight-site pass may lose original sites. Cap each pattern separately.
    options = [(n,m) for n in range(4) for m in range(4) if n+m and (clipped or n+m<=3)]
    plans = []
    for plan in product(options,repeat=3):
        if any(m and a not in wide_angles for a,(_,m) in zip(angles,plan)):
            continue
        def hits(r):
            return sum(n*r["minimum_outliers"][a]+m*r["paired"][a]
                       for a,(n,m) in zip(angles,plan))
        kept = sum(hits(r)>2 for r in targets)
        plans.append((-kept,sum(4*n+8*m for n,m in plan),sum(n+m for n,m in plan),plan))
    negative,readings,visits,plan = min(plans)
    return dict(blocked_deg=90*blocked,baseline=len(targets),retained=-negative,
                readings=readings,visits=visits,best_cheaper=max(
                    (-k for k,c,_,_ in plans if c<readings),default=None),
                schedule=[dict(angle_deg=90*a,four_site=n,eight_site=m) for a,(n,m) in zip(angles,plan)])


def field_study(rows, offsets):
    import numpy as np
    from scripts.check_bushing_transfer import mirrored_offsets

    # Axis-aligned sensor, recentered on the pattern. Include the full swept spot.
    spots = np.array(offsets)
    def span(pattern):
        return (np.ptp(pattern,axis=0)+2*(40+50)).tolist()
    narrow,wide = span(spots),span(mirrored_offsets(spots))
    cases = []
    for width,height in ((6400,2400),(2400,6400),(6400,6400),(6000,6000)):
        def fits(size,i):
            x,z = size if i%2==0 else size[::-1]
            return x<=width and z<=height
        if not all(fits(narrow,i) for i in range(4)):
            raise ValueError("The four-site control must fit every direction")
        angles = [i for i in range(4) if fits(wide,i)]
        cases.append(dict(field_um=[width,height],paired_deg=[90*i for i in angles],
                          plans=[recovery(rows,b,angles) for b in range(4)]))
    return dict(four_site_um=narrow,eight_site_um=wide,cases=cases)


def roll_study(rows, offsets):
    import numpy as np
    from scripts.check_bushing_transfer import mirrored_offsets

    # Keep spot locations and registration axes fixed. Rotate only the sensor window.
    points = mirrored_offsets(np.array(offsets))
    corners = (points[:,None,:]+np.array(list(product((-90,90),repeat=2)))).reshape(-1,2)
    center = (corners.min(axis=0)+corners.max(axis=0))/2
    trials = []
    for angle in range(90):
        c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
        axes = np.array([[c,-s],[s,c]])
        projected = corners @ axes
        lo,hi = projected.min(axis=0),projected.max(axis=0)
        trials.append(dict(angle_deg=angle,side_um=round(float(max(hi-lo)),6),
                           center_um=np.round(((lo+hi)/2) @ axes.T,6).tolist(),
                           fixed_center_side_um=round(float(2*np.abs(projected-center@axes).max()),6)))
    best = min(trials,key=lambda r:r["side_um"])
    side = 4500
    usable = [r["angle_deg"] for r in trials if r["side_um"]<=side]
    return dict(field_side_um=side,best=best,original_center_um=center.tolist(),
                usable_deg=usable,minimum_fixed_center_side_um=min(r["fixed_center_side_um"] for r in trials),
                neighbors=[r for r in trials if abs(r["angle_deg"]-best["angle_deg"])==1],
                plans=[recovery(rows,b) for b in range(4)] if usable else [])


def swept_side(points, error_deg, drift_um):
    """Square field at fixed center (-1000,1985), roll 45° plus or minus error."""
    if not 0<=error_deg<=45 or drift_um<0:
        raise ValueError("Invalid roll or centering error")
    half = 90+drift_um
    edge = math.radians(45-error_deg)
    extent = 0.
    for x,z in points:
        # Symmetry of both field axes and the roll interval lets us fold to [0,45°].
        a,b = sorted((abs(x+1000)+half,abs(z-1985)+half),reverse=True)
        angle = max(edge,math.atan2(b,a))
        extent = max(extent,a*math.cos(angle)+b*math.sin(angle))
    return 2*extent


def alignment_study(offsets):
    import numpy as np
    from scripts.check_bushing_transfer import mirrored_offsets

    points = mirrored_offsets(np.array(offsets)).tolist()
    cases = []
    for drift in (0,5,8,9,10):
        # Integer millidegrees. Test the immediately following setting too.
        lo,hi = -1,45001
        while hi-lo>1:
            mid = (lo+hi)//2
            if swept_side(points,mid/1000,drift)<=4500:
                lo = mid
            else:
                hi = mid
        cases.append(dict(extra_center_error_um=drift,
                          last_fit_deg=lo/1000 if lo>=0 else None,
                          first_miss_deg=hi/1000 if hi<=45000 else None,
                          side_at_nominal_um=round(swept_side(points,0,drift),6),
                          side_at_one_degree_um=round(swept_side(points,1,drift),6)))
    return dict(field_side_um=4500,center_um=[-1000,1985],nominal_deg=45,cases=cases)


def persistent_direction(rows):
    """One angle may lie on every visit. Confirm only across distinct angles."""
    from scripts.check_probe_order import protected_by_votes

    targets = [r for r in rows if sum(r["minimum_outliers"])>2]
    def solve(wide):
        # Three positive visits at one direction already exceed the two-dropout budget.
        options = [(n,m) for n in range(4) for m in range(4-n) if wide or not m]
        key = "paired" if wide else "minimum_outliers"
        possible = [r for r in targets if sum(v>0 for v in r[key])>=3]
        plans = []
        for plan in product(options,repeat=4):
            readings = sum(4*n+8*m for n,m in plan)
            visits = sum(n+m for n,m in plan)
            retained = sum(protected_by_votes(
                [n*r["minimum_outliers"][i]+m*r["paired"][i] for i,(n,m) in enumerate(plan)],2)
                for r in possible)
            plans.append((readings,visits,plan,retained))
        cost,visits,plan,_ = min(p for p in plans if p[3]==len(possible))
        return dict(protected=[r["name"] for r in possible],
                    unreachable=[r["name"] for r in targets if r not in possible],
                    readings=cost,visits=visits,counts=[list(pair) for pair in plan],
                    best_cheaper=max((p[3] for p in plans if p[0]<cost),default=None))
    return dict(angles_deg=[0,90,180,270],targets=len(targets),four_site=solve(False),mixed=solve(True))


def study(data, recover=False, field=False, roll=False, alignment=False,persistent=False):
    path = data/"workcell-web-400-mirror.json"
    prior = json.loads(path.read_bytes())
    base = json.loads((data/"workcell-web-400-quarter-turns.json").read_text())
    rows = prior["rows"]
    if prior["sha256"]!=base["sha256"] or len(rows)!=36 or any(
        r["name"]!=b["name"] or r["minimum_outliers"]!=b["minimum_outliers"]
        for r,b in zip(rows,base["rows"],strict=True)):
        raise ValueError("Four-visit control mismatch")
    if recover or field or roll or alignment or persistent:
        if any(prior[k]!=base[k] for k in ("step_um","offsets_um")) or any(
                len(r["paired"])!=4 or any(not s<=p<=s+4 for s,p in
                zip(r["minimum_outliers"],r["paired"],strict=True)) for r in rows):
            raise ValueError("Inconsistent paired control")
        if persistent:
            result = persistent_direction(rows)
            result["quarter_turns_sha256"] = hashlib.sha256((data/"workcell-web-400-quarter-turns.json").read_bytes()).hexdigest()
        elif alignment:
            result = alignment_study(prior["offsets_um"])
        elif roll or field:
            result = (roll_study if roll else field_study)(rows,prior["offsets_um"])
        else:
            result = dict(cases=[recovery(rows,b) for b in range(4)])
        return dict(sha256=prior["sha256"],mirror_report_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**result)
    cases = [dict(eight_site_deg=90*p,omitted_deg=90*s,coverage=scores(rows,p,s))
             for p,s in permutations(range(4),2)]
    folds = []
    for tray in range(4):
        test = [r for r in rows if r["name"].startswith(f"bushing-{tray}-")]
        if len(test)!=9:
            raise ValueError("Expected nine bushings per tray")
        train = [r for r in rows if r not in test]
        p,s = choose(train)
        folds.append(dict(excluded_tray=tray,eight_site_deg=90*p,omitted_deg=90*s,
                          training=scores(train,p,s),held_out=scores(test,p,s)))
    return dict(sha256=prior["sha256"],mirror_report_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                cases=cases,folds=folds,held_out_total=list(map(sum,zip(*(f["held_out"] for f in folds)))))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--persistent",action="store_true",help="Require confirmation across distinct directions")
    mode.add_argument("--alignment",action="store_true",help="Bound joint roll and field centering error")
    mode.add_argument("--roll",action="store_true",help="Check the mirrored pattern in a rotated square sensor window")
    mode.add_argument("--field",action="store_true",help="Constrain paired visits by a fixed sensor field")
    mode.add_argument("--recover",action="store_true",help="Mix four and eight sites after losing one approach")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2))
