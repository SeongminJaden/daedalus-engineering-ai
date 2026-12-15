"""Stress-test one archived peak increase under unequal roller stiffness."""
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid, scaled_forces


def leader_summary(a,b,phases,angles,ratios,epsilon):
    """Possible largest channels with independent bounded readout errors."""
    selected = (a.max(axis=-1)<=.4)&(b.max(axis=-1)<=.4)
    x,y = a[selected],b[selected]
    if not len(x):
        raise ValueError("No matched cases within the peak limit")
    indices = np.argwhere(selected)
    def witness(i):
        p,t,k = indices[i]
        return dict(phase_deg=phases[p],angle_deg=angles[t],ratios=ratios[k],
                    source=x[i].tolist(),web=y[i].tolist())
    # A common leader must be close enough to the maximum in both vectors.
    gaps = np.maximum(x.max(axis=1,keepdims=True)-x,y.max(axis=1,keepdims=True)-y)
    threshold = gaps.min(axis=1)/2
    table = np.zeros((3,3),dtype=int)
    np.add.at(table,(x.argmax(axis=1),y.argmax(axis=1)),1)
    different = np.flatnonzero(threshold>0)
    weakest = different[threshold[different].argmin()] if len(different) else None
    return dict(count=len(x),nominal_transitions=table.tolist(),channel_error=epsilon,
                disjoint=int((threshold>epsilon).sum()),first_overlap=threshold.min(),
                first_positive=None if weakest is None else threshold[weakest],
                weakest_change=None if weakest is None else witness(weakest),
                limiting=witness(threshold.argmin()),last_overlap=threshold.max(),
                strongest=witness(threshold.argmax()))


def screen_summary(a,b,phases,angles,ratios,epsilon):
    """Apply bounded errors to the 40% screen and peak locations together."""
    left,right = a.max(axis=-1),b.max(axis=-1)
    worst = np.maximum(left,right)
    gaps = np.maximum(left[...,None]-a,right[...,None]-b)
    distinct = gaps.min(axis=-1)>2*epsilon
    def group(mask):
        return dict(count=int(mask.sum()),disjoint=int((mask&distinct).sum()))
    def nearest(mask):
        if not mask.any():
            return None
        i,j,k = np.unravel_index(np.where(mask,abs(worst-.4),np.inf).argmin(),worst.shape)
        return dict(phase_deg=phases[i],angle_deg=angles[j],ratios=ratios[k],
                    source=a[i,j,k].tolist(),web=b[i,j,k].tolist())
    return dict(channel_error=epsilon,count=int(worst.size),
                guaranteed=group(worst+epsilon<=.4),nominal=group(worst<=.4),
                possible=group(worst-epsilon<=.4),
                guaranteed_crossings=int(((left+epsilon<=.4)&(right-epsilon>.4)).sum()),
                nearest_inside=nearest(worst<=.4),nearest_outside=nearest(worst>.4))


def normalized_bounds(values,error):
    """Extreme largest channel divided by the sum under independent gain errors."""
    low,high = values*(1-error),values*(1+error)
    cap = low.max(axis=-1,keepdims=True)
    minimum = cap[...,0]/np.minimum(high,cap).sum(axis=-1)
    maximum = (high/(low.sum(axis=-1,keepdims=True)+high-low)).max(axis=-1)
    return minimum,maximum


def gain_summary(a,b,phases,angles,ratios):
    rows = []
    for error in (0.,.001,.0025,.005,.01):
        _,upper_a = normalized_bounds(a,error)
        lower,upper = normalized_bounds(b,error)
        if upper_a.max()>.4:
            raise ValueError("Source no longer always within the limit")
        inside,outside = upper<=.4,lower>.4
        rows.append(dict(error=error,max_source=upper_a.max(),always_within=int(inside.sum()),
                         always_above=int(outside.sum()),uncertain=int((~inside&~outside).sum())))
    # Look for an interior gain that changes the screening decision.
    error = .005
    lower,_ = normalized_bounds(b,error)
    corners = []
    for gain in product((1-error,1+error),repeat=3):
        z = b*gain
        corners.append(z.max(axis=-1)/z.sum(axis=-1))
    bound = np.minimum.reduce(corners)
    missed = (bound>.4)&(lower<=.4)
    i,j,k = np.unravel_index(np.where(missed,bound-lower,-1).argmax(),lower.shape)
    v = b[i,j,k]
    gains = np.minimum(1+error,(1-error)*v.max()/v)
    return dict(rows=rows,corner_check=dict(error=error,phase_deg=phases[i],angle_deg=angles[j],
                ratios=ratios[k],web=b[i,j,k].tolist(),minimum=lower[i,j,k],corner_minimum=bound[i,j,k],
                gains=gains.tolist(),missed=int(missed.sum())))


def fixed_gain_summary(source,web):
    """Use one calibration for every matched setting and both geometries."""
    error = .005
    _,upper_source = normalized_bounds(source,error)
    if upper_source.max()>.4:
        raise ValueError("Source may exceed the bound")
    lower,upper = normalized_bounds(web,error)
    uncertain = (lower<=.4)&(upper>.4)
    values = web[uncertain]
    baseline = values.max(axis=1)>.4*values.sum(axis=1)
    fixed = int((lower>.4).sum())
    levels = np.arange(9950,10051,5)
    gains = np.array(list(product(levels,repeat=3)))/10000
    cases = []
    for triple in gains:
        v = values*triple
        over = v.max(axis=1)>.4*v.sum(axis=1)
        cases.append((fixed+int(over.sum()),int((over!=baseline).sum()),triple.tolist()))
    def result(row):
        return dict(over=row[0],changed=row[1],gains=row[2])
    return dict(error=error,step=.0005,calibrations=len(cases),settings=int(lower.size),
                nominal_over=fixed+int(baseline.sum()),uncertain=int(uncertain.sum()),
                minimum=result(min(cases)),maximum=result(max(cases)),
                most_changes=result(max(cases,key=lambda r:r[1])))


def study(data,*,local=False,opposite=False,leaders=False,screen=False,gain=False,fixed_gain=False):
    gain = gain or fixed_gain
    leaders = leaders or gain
    leaders = leaders or screen
    opposite = opposite or leaders
    local = local or opposite
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    prior = read("peaks-13")
    case = max((w for w in prior["comparisons"]["WWW"]["extrema"] if w["metric"]=="peak"),
               key=lambda w:w["delta"])
    ratios = list(product((.99,1.1,1.21),repeat=3))
    def solve(lanes,settings,levels):
        return [scaled_forces(lanes,dict(settings,stiffness_ratios=k),1.) for k in levels]

    command = read("roller-persistence")["command_deg"]
    phases = [[-v for v in case["phase_deg"]] if opposite else case["phase_deg"]]
    if local:
        phases = [[x+dx,y+dy] for x,y in phases for dx,dy in product((i/4 for i in range(-4,5)),repeat=2)]
    _,ticks,loads = force_grid(data,ratios,(command,None),center=prior["center"],
                               phase_pairs=phases,evaluate=solve,tick_indices=[0,25,50] if local else None)
    angles = ticks[0]/1000
    if leaders:
        a,b = (loads[key][:,0] for key in ("source","decoded"))
        archive = read("opposite-peak-13")
        for i,row in enumerate(archive["rows"]):
            count = int(((a[i].max(axis=-1)<=.4)&(b[i].max(axis=-1)<=.4)).sum())
            if row["phase_deg"]!=phases[i] or count!=archive["per_phase"]-row["crossings"]-row["reverse"]-row["both_over"]:
                raise ValueError("Changed phase controls")
        if fixed_gain:
            return dict(job=prior["job"],center=prior["center"],**fixed_gain_summary(a,b))
        if gain:
            return dict(job=prior["job"],center=prior["center"],**gain_summary(a,b,phases,angles,ratios))
        summarize = screen_summary if screen else leader_summary
        return dict(job=prior["job"],center=prior["center"],
                    **summarize(a,b,phases,angles,ratios,read("phase-locked-13")["channel_error"]))
    if local:
        rows = []
        for i,phase in enumerate(phases):
            source,web = (loads[key][i,0] for key in ("source","decoded"))
            a,b = source.max(axis=-1),web.max(axis=-1)
            j,k = np.unravel_index((b-a).argmin(),a.shape)
            rows.append(dict(phase_deg=phase,max_source=a.max(),min_web=b.min(),
                             crossings=int(((a<=.4)&(b>.4)).sum()),reverse=int(((a>.4)&(b<=.4)).sum()),
                             minimum_delta=b[j,k]-a[j,k],angle_deg=angles[j],ratios=ratios[k],
                             source=source[j,k].tolist(),web=web[j,k].tolist()))
            if opposite:
                rows[-1].update(decreases=int((b<a).sum()),both_over=int(((a>.4)&(b>.4)).sum()),
                                maximum_delta=(b-a).max())
        return dict(job=prior["job"],center=prior["center"],angles_deg=angles.tolist(),
                    per_phase=len(angles)*len(ratios),rows=rows)
    a,b = (loads[key][0,0] for key in ("source","decoded"))
    for values,key in ((a,"source"),(b,"candidate")):
        np.testing.assert_allclose(values[angles==case["angle_deg"],ratios.index((1.1,)*3)][0],
                                   case[key],atol=1e-10,rtol=0)
    left,right = a.max(axis=-1),b.max(axis=-1)
    delta = right-left
    def witness(i,j,k):
        return dict(angle_deg=angles[i],source_k=ratios[j],web_k=ratios[k],
                    source=a[i,j].tolist(),web=b[i,k].tolist(),delta=right[i,k]-left[i,j])

    def matched(index):
        i,j = np.unravel_index(index,delta.shape)
        return witness(i,j,j)

    i = (right.min(axis=1)-left.max(axis=1)).argmin()
    return dict(job=prior["job"],center=prior["center"],phase_deg=case["phase_deg"],
                matched_count=int(delta.size),minimum=matched(delta.argmin()),maximum=matched(delta.argmax()),
                independent_minimum=witness(i,left[i].argmax(),right[i].argmin()),
                max_source=left.max(),min_web=right.min(),
                rows=[dict(ratios=k,minimum=delta[:,j].min(),maximum=delta[:,j].max(),
                           web_only_over_40=int(((right[:,j]>.4)&(left[:,j]<=.4)).sum()))
                      for j,k in enumerate(ratios)])


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local",action="store_true",help="Vary neighbor phases at three center angles")
    parser.add_argument("--opposite",action="store_true",help="Center the local grid on the opposite neighbor shifts")
    parser.add_argument("--leaders",action="store_true",help="Compare busiest rollers below the bound on the opposite grid")
    parser.add_argument("--screen",action="store_true",help="Include channel error in the 40% screen")
    parser.add_argument("--gain",action="store_true",help="Normalize channels with independent multiplicative errors")
    parser.add_argument("--fixed-gain",action="store_true",help="Use the same calibration at every setting")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
