"""Order four workcell visits to shorten positive inspections under missing returns."""
import argparse
from fractions import Fraction
import hashlib
from itertools import permutations, product
import json
from pathlib import Path


def visit_counts(parts, order, losses):
    # A first observed outlier ends the scan. An adversary can suppress the
    # first 'losses' reliable outliers in total, including across visits.
    visits = []
    for row in parts:
        seen = 0
        for index,angle in enumerate(order,1):
            seen += row["minimum_outliers"][angle]
            if seen>losses:
                break
        visits.append(index)
    return visits


def best_order(parts, losses):
    return min(permutations(range(4)),key=lambda order:sum(visit_counts(parts,order,losses)))


def evaluate(parts, order, losses, home=False):
    counts = visit_counts(parts,order,losses)
    # Returning to zero after a longer prefix cannot shorten the closed route.
    arcs = [min(abs(a-b),4-abs(a-b)) for a,b in zip(order,order[1:])]
    travel = sum(sum(arcs[:n-1]) for n in counts)
    if home:
        travel += sum(min(order[0],4-order[0])+min(order[n-1],4-order[n-1]) for n in counts)
    return dict(quarter_turns=travel,angles_deg=[90*i for i in order],visits=sum(counts),
                stop_histogram=[counts.count(k) for k in range(1,5)])


def frontier(parts, losses, home):
    points = {}
    for order in permutations(range(4)):
        result = evaluate(parts,order,losses,home)
        points.setdefault((result["visits"],result["quarter_turns"]),result)
    rows = []
    for v,t in sorted(points):
        if any(a<=v and b<=t and (a,b)!=(v,t) for a,b in points):
            continue
        # v + r*t <= a + r*b for every competing order at cost ratio r.
        low = max([Fraction(0)]+[Fraction(v-a,b-t) for a,b in points if b>t])
        high = min((Fraction(a-v,t-b) for a,b in points if b<t),default=None)
        interval = [str(low),str(high) if high is not None else None]
        rows.append(dict(**points[v,t],optimal_ratio=interval if high is None or low<=high else None))
    return rows


def transfer(parts, losses, ratio):
    """Fit a closed route on three trays and score only the excluded tray."""
    def cost(row):
        return row["visits"] + ratio*row["quarter_turns"]

    folds = []
    for tray in range(4):
        prefix = f"bushing-{tray}-"
        train = [row for row in parts if not row["name"].startswith(prefix)]
        held = [row for row in parts if row["name"].startswith(prefix)]
        if len(held)!=9:
            raise ValueError("Incomplete tray")
        order = min(permutations(range(4)),key=lambda o:cost(evaluate(train,o,losses,True)))
        result = evaluate(held,order,losses,True)
        baseline = evaluate(held,range(4),losses,True)
        folds.append(dict(tray=tray,**result,baseline_cost=str(cost(baseline)),
                          delta=str(cost(result)-cost(baseline))))
    return dict(losses=losses,ratio=str(ratio),folds=folds,
                baseline_cost=str(sum(Fraction(r["baseline_cost"]) for r in folds)),
                delta=str(sum(Fraction(r["delta"]) for r in folds)))


def blocked_direction(parts, losses, blocked):
    """Replace an unavailable direction with a second pass at one reachable angle."""
    baseline = {r["name"] for r in parts if r["total"]>losses}
    def covered(repeat=None):
        return {r["name"] for r in parts
                if r["total"]-r["minimum_outliers"][blocked]
                +(0 if repeat is None else r["minimum_outliers"][repeat])>losses}

    remaining = covered()
    choices = []
    for angle in range(4):
        if angle==blocked:
            continue
        restored = covered(angle)
        choices.append(dict(repeat_deg=90*angle,retained=len(restored & baseline),
                            still_missing=sorted(baseline-restored),additional=sorted(restored-baseline)))
    return dict(losses=losses,blocked_deg=90*blocked,baseline=len(baseline),
                lost=sorted(baseline-remaining),choices=choices)


def recovery(parts, losses, blocked):
    """Minimize added passes after one visit to each reachable direction."""
    angles = [i for i in range(4) if i!=blocked]
    baseline = {r["name"]:[r["minimum_outliers"][i] for i in angles]
                for r in parts if r["total"]>losses}
    unreachable = sorted(name for name,v in baseline.items() if not any(v))
    # More than losses + 1 visits at one angle cannot improve a binary verdict.
    plans = []
    for counts in product(range(1,losses+2),repeat=3):
        retained = sum(sum(n*m for n,m in zip(counts,v))>losses for v in baseline.values())
        plans.append((sum(counts),-retained,counts))
    target = len(baseline)-len(unreachable)
    visits,_,counts = min(plan for plan in plans if -plan[1]==target)
    shorter = max((-n for cost,n,_ in plans if cost<visits),default=None)
    return dict(losses=losses,blocked_deg=90*blocked,baseline=len(baseline),
                unreachable=unreachable,recovered_total=target,minimum_visits=visits,
                best_shorter=shorter,visits_deg=[90*i for i,n in zip(angles,counts) for _ in range(n)])


def protected_by_votes(values,losses):
    # One visit can be erased by corruption. Another may remain positive
    # without triggering a two-visit alarm. Suppress the rest with dropouts.
    return sum(sorted(values)[:-2])>losses


def corrupt_visit(parts):
    """Require two distinct positive exposures to reject a single false frame."""
    cases = []
    for losses in range(3):
        targets = [r for r in parts if r["total"]>losses]
        def retained(counts):
            return [r["name"] for r in targets if protected_by_votes(
                [v for v,n in zip(r["minimum_outliers"],counts) for _ in range(n)],losses)]
        initial = retained((1,1,1,1))
        # At most two visits are discarded. Every positive visit adds at least one.
        plans = []
        for counts in product(range(losses+4),repeat=4):
            plans.append((sum(counts),len(retained(counts)),counts))
        visits,_,best = min(p for p in plans if p[1]==len(targets))
        cases.append(dict(losses=losses,targets=[r["name"] for r in targets],
                          retained_at_four=initial,visits=visits,counts=list(best),
                          best_shorter=max(n for v,n,_ in plans if v<visits)))
    return cases


def study(data, tradeoff=False, held_out=False, blocked=False, recover=False, corrupt=False):
    path = data/"workcell-web-400-quarter-turns.json"
    raw = path.read_bytes()
    prior = json.loads(raw)
    parts = prior["rows"]
    if len(parts)!=36 or any(sum(r["minimum_outliers"])!=r["total"] for r in parts):
        raise ValueError("Expected the complete four-visit control")
    if corrupt:
        return dict(sha256=prior["sha256"],control_sha256=hashlib.sha256(raw).hexdigest(),
                    angles_deg=[0,90,180,270],cases=corrupt_visit(parts))
    report = []
    for losses in range(3):
        if recover:
            report.extend(recovery(parts,losses,b) for b in range(4))
            continue
        if blocked:
            report.extend(blocked_direction(parts,losses,b) for b in range(4))
            continue
        if held_out:
            report.extend(transfer(parts,losses,r) for r in (Fraction(1,40),Fraction(1,10)))
            continue
        if tradeoff:
            report.append(dict(losses=losses,free=frontier(parts,losses,False),
                               home=frontier(parts,losses,True)))
            continue
        folds = []
        for tray in range(4):
            held = [r for r in parts if r["name"].startswith(f"bushing-{tray}-")]
            if len(held)!=9:
                raise ValueError("Incomplete tray")
            order = best_order([r for r in parts if r not in held],losses)
            folds.append(dict(tray=tray,**evaluate(held,order,losses)))
        report.append(dict(losses=losses,protected=sum(r["total"]>losses for r in parts),
                           original=evaluate(parts,range(4),losses),
                           optimized=evaluate(parts,best_order(parts,losses),losses),
                           excluded_visits=sum(r["visits"] for r in folds),
                           excluded_quarter_turns=sum(r["quarter_turns"] for r in folds),folds=folds))
    return dict(sha256=prior["sha256"],control_sha256=hashlib.sha256(raw).hexdigest(),
                worst_cases=report)


def arc(a,b):
    gap = abs(a-b)//90
    return min(gap,4-gap)


def checkpoints(plan):
    """Wait for a report at each selected group end, including the final pose."""
    actions = plan["actions"]
    angles = sorted({a["angle_deg"] for a in actions})
    if len(angles)!=3 or plan["blocked_deg"] in angles:
        raise ValueError("Expected three accessible poses")
    routes = []
    for order in permutations(angles):
        path = order+(0,)
        turns = sum(arc(a,b) for a,b in zip((0,)+order,path))
        for mask in range(4):
            stops = [i for i in range(3) if i==2 or mask & (1<<i)]
            costs = []
            for action in actions:
                pose = action["angle_deg"]
                end = next(i for i in stops if i>=order.index(pose))
                a,b = path[end:end+2]
                extra = arc(a,pose)+arc(pose,b)-arc(a,b)
                costs.append(plan["normal_readings"]+action["retry_sites"]+4*(turns+extra))
            routes.append((max(costs),order,tuple(order[i] for i in stops)))
    fixed = late_retry(plan)["fixed_cost_at_four"]
    choices = []
    for n in range(1,4):
        cost,order,stops = min(r for r in routes if len(r[2])==n)
        choices.append(dict(order_deg=list(order),check_deg=list(stops),cost_before_wait=cost,
                            wait_budget_per_check=str(Fraction(fixed-cost,n))))
    return dict(blocked_deg=plan["blocked_deg"],fixed_cost=fixed,choices=choices)


def late_retry(plan):
    """One flagged pass, reported at the last pose or after returning to zero."""

    actions = plan["actions"]
    angles = sorted({a["angle_deg"] for a in actions})
    if len(angles)!=3 or plan["blocked_deg"] in angles:
        raise ValueError("Expected three accessible poses")
    routes = []
    for order in permutations(angles):
        turns = sum(arc(a,b) for a,b in zip((0,)+order,order+(0,)))
        routes.append((turns,order))
    base = min(routes)[0]
    def evaluate(route,home):
        turns,order = route
        end = 0 if home else order[-1]
        events = []
        for a in actions:
            pose = a["angle_deg"]
            extra = arc(end,pose)+arc(pose,0)-arc(end,0)
            reads = plan["normal_readings"]+a["retry_sites"]
            excess = turns+extra-base
            saved = plan["fixed_readings"]-reads
            events.append((excess,saved))
        ratios = [Fraction(saved,extra) for extra,saved in events if extra]
        return dict(order_deg=list(order),peak_turns=base+max(e for e,_ in events),
                    break_even=str(min(ratios)) if ratios else None,
                    worst_cost_at_four=max(plan["fixed_readings"]-saved+4*(base+e) for e,saved in events))
    def best(home):
        return min((evaluate(r,home) for r in routes),
                   key=lambda r:(r["worst_cost_at_four"],r["peak_turns"],r["order_deg"]))
    return dict(blocked_deg=plan["blocked_deg"],fixed_turns=base,
                fixed_cost_at_four=plan["fixed_readings"]+4*base,
                last_pose=best(False),after_home=best(True))


def pipeline_cost(plan, order, latency):
    """Reports arrive independently after each exposure. Poll on leaving each pose."""
    ends,events = [],[]
    clock = previous = 0
    for angle in order:
        clock += 4*arc(previous,angle)
        for action in plan["actions"]:
            if action["angle_deg"]==angle:
                for _ in range(action["occurrences"]):
                    clock += action["lost_sites"]
                    events.append((clock+latency,angle,action["retry_sites"]))
        ends.append(clock)
        previous = angle
    base = clock+4*arc(previous,0)
    worst = base+latency  # No outage: the last exposure still needs confirmation.
    for ready,pose,retry in events:
        i = next((i for i,end in enumerate(ends) if ready<=end),len(order)-1)
        here,following = order[i],(order+(0,))[i+1]
        detour = arc(here,pose)+arc(pose,following)-arc(here,following)
        worst = max(worst,base+max(0,ready-ends[i])+retry+4*detour)
    return worst


def pipeline(plan):
    angles = sorted({a["angle_deg"] for a in plan["actions"]})
    old = checkpoints(plan)
    cases = []
    for latency in (0,4,8,16):
        cost,order = min((pipeline_cost(plan,order,latency),order) for order in permutations(angles))
        serial = min(c["cost_before_wait"]+latency*len(c["check_deg"]) for c in old["choices"])
        cases.append(dict(latency=latency,order_deg=list(order),overlapped=cost,serial=serial))
    return dict(blocked_deg=plan["blocked_deg"],fixed=old["fixed_cost"],cases=cases)


def report_jitter(plan):
    """Compare immediate polling with holding flags until a fixed release time."""
    angles = sorted({a["angle_deg"] for a in plan["actions"]})
    costs = {order:[pipeline_cost(plan,order,t) for t in range(17)]
             for order in permutations(angles)}
    # Only one flag can trigger a detour. Its delay alone controls the retry.
    # With no outage, the latest possible completion uses the maximum delay.
    cases = []
    for bound in (4,8,9,12,16):
        held,route = min((v[bound],o) for o,v in costs.items())
        immediate,order = min((max(v[:bound+1]),o) for o,v in costs.items())
        cases.append(dict(max_delay=bound,immediate=immediate,order_deg=list(order),
                          held=held,held_order_deg=list(route),
                          unbuffered_costs_on_held_route=costs[route][:bound+1]))
    return dict(blocked_deg=plan["blocked_deg"],fixed=late_retry(plan)["fixed_cost_at_four"],cases=cases)


def late_study(data,check=False,overlap=False,jitter=False):
    raw = (data/"workcell-web-400-retry.json").read_bytes()
    prior = json.loads(raw)
    compare = report_jitter if jitter else pipeline if overlap else checkpoints if check else late_retry
    return dict(sha256=prior["sha256"],retry_sha256=hashlib.sha256(raw).hexdigest(),
                cases=[dict(interval_deg=c["interval_deg"],plans=[compare(p) for p in c["plans"]])
                       for c in prior["cases"]])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--jitter",action="store_true",help="Bound the effect of variable report delays")
    mode.add_argument("--overlap",action="store_true",help="Overlap exposure reporting and later visits")
    mode.add_argument("--checkpoints",action="store_true",help="Compare when to wait for outage flags")
    mode.add_argument("--late",action="store_true",help="Compare delayed retry travel with fixed redundancy")
    mode.add_argument("--corrupt",action="store_true",help="Reject a single unflagged corrupt exposure")
    mode.add_argument("--recover",action="store_true",help="Bound recovery with repeated accessible passes")
    mode.add_argument("--blocked",action="store_true",help="Replace one unavailable inspection direction")
    mode.add_argument("--held-out",action="store_true",help="Test closed routes on unseen trays")
    mode.add_argument("--tradeoff",action="store_true",help="Compare visits and angular travel")
    args = vars(parser.parse_args())
    data = Path("docs/physical_ai")
    jitter,overlap = args.pop("jitter"),args.pop("overlap")
    check,late = args.pop("checkpoints"),args.pop("late")
    print(json.dumps(late_study(data,check,overlap,jitter) if check or late or overlap or jitter else study(data,**args),indent=2))
