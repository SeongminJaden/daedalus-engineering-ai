"""Compare every four-direction subset with the eight archived job 400 measurements."""
import argparse
import hashlib
from itertools import combinations
import json
from pathlib import Path

import numpy as np


def compare(data):
    keys = ("steps","opposite-steps","perpendicular-steps","cross-steps","step-predictions")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    a,b,c,d,diagonal = map(json.loads,raw.values())
    if diagonal["inputs"]!={k:hashes[k] for k in keys[:-1]} or diagonal["angles_deg"]!=[45,135,225,315]:
        raise ValueError("Changed step inputs")
    sites,values = [],[]
    for group in zip(*(s["rows"] for s in (a,c,b,d,diagonal)),strict=True):
        name = group[0]["site"]
        if any(r["site"]!=name for r in group) or name in sites:
            raise ValueError("Mismatched sites")
        sites.append(name)
        values.append([v for r,q in zip(group[:4],group[4]["observed_um"],strict=True)
                       for v in (r["step_change_um"],q)])
    changes = np.array(values)
    if not np.isfinite(changes).all():
        raise ValueError("Incomplete observations")
    peak = abs(changes).max(axis=1)
    angles = np.arange(8)*45
    rows = []
    for subset in combinations(range(8),4):
        measured = abs(changes[:,subset]).max(axis=1)
        loss = peak-measured
        worst = int(loss.argmax())
        rows.append(dict(angles_deg=angles[list(subset)].tolist(),above_100=int((measured>100).sum()),
                         missed=[sites[i] for i in np.flatnonzero((peak>100)&(measured<=100))],
                         peak_recovered=int((loss==0).sum()),mean_shortfall_um=float(loss.mean()),
                         worst_site=sites[worst],worst_shortfall_um=float(loss[worst])))
    return dict(inputs=hashes,angles_deg=angles.tolist(),sites=sites,changes_um=values,
                above_100=int((peak>100).sum()),subsets=rows)


def loss_screen(data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes()
           for k in ("step-coverage","angle-transfer","steps")}
    base,transfer,steps = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if base!=compare(data) or steps["pitch_um"]!=500 or steps["n"]!=transfer["n"]:
        raise ValueError("Inconsistent inspection settings")
    sites = base["sites"]
    if sites!=[r["site"] for r in transfer["rows"]] or len(sites)!=36:
        raise ValueError("Mismatched transfer sites")
    fixed = []
    for row in transfer["rows"]:
        sample, = [r for r in row["samples"] if r["pitch_um"]==500]
        fixed.append(sample["median_change_um"])
    fixed = np.array(fixed)
    if not np.isfinite(fixed).all():
        raise ValueError("Missing transfer sample")
    values = np.array(base["changes_um"])
    lowest = values.min(axis=1)
    worst = int(np.argmax(fixed-lowest))
    rows = []
    for threshold in range(100,601,100):
        flagged = values<=-threshold
        baseline = flagged.any(axis=1)
        single = fixed<=-threshold
        missed = baseline & ~single
        # Keep the fixed direction and enumerate the smallest additions covering all misses.
        for size in range(9):
            choices = [list(combo) for combo in combinations(range(8),size)
                       if flagged[missed][:,combo].any(axis=1).all()]
            if choices:
                break
        rows.append(dict(threshold_um=threshold,eight_count=int(baseline.sum()),fixed_count=int(single.sum()),
                         missed=[sites[i] for i in np.flatnonzero(missed)],
                         fixed_only=[sites[i] for i in np.flatnonzero(single & ~baseline)],
                         increases_at_missed_sites=int((missed & (fixed>0)).sum()),
                         minimum_additions_deg=[[base["angles_deg"][j] for j in c] for c in choices]))
    return dict(inputs=hashes,fixed_deg=transfer["angle_deg"],pitch_um=500,
                largest_gap=dict(site=sites[worst],fixed_change_um=fixed[worst],
                                 lowest_change_um=lowest[worst],
                                 angle_deg=base["angles_deg"][int(values[worst].argmin())]),rows=rows)


def tray_validation(data,*,dense=False,redundant=False):
    """Select minimum direction sets without observations from the evaluation tray."""
    raw = (data/"workcell-web-400-step-coverage.json").read_bytes()
    base = json.loads(raw)
    sites = base["sites"]
    if base!=compare(data) or set(sites)!={f"bushing-{i}-{j}" for i in range(4) for j in range(9)}:
        raise ValueError("Unexpected workcell coverage")
    values = np.array(base["changes_um"])
    angles = base["angles_deg"]
    hashes = dict(coverage_sha256=hashlib.sha256(raw).hexdigest())
    if dense:
        raw_mid = (data/"workcell-web-400-midpoint-screen.json").read_bytes()
        mid = json.loads(raw_mid)
        prior = (data/"workcell-web-400-tray-validation.json").read_bytes()
        if (mid["validation_sha256"]!=hashlib.sha256(prior).hexdigest() or
                json.loads(prior)["coverage_sha256"]!=hashes["coverage_sha256"] or
                mid["pitch_um"]!=500 or mid["midpoint_angles_deg"]!=[a+22.5 for a in angles] or
                [r["site"] for r in mid["rows"]]!=sites):
            raise ValueError("Inconsistent midpoint archive")
        extra = np.array([r["midpoint_changes_um"] for r in mid["rows"]])
        if extra.shape!=values.shape or not np.isfinite(extra).all():
            raise ValueError("Incomplete midpoint observations")
        values = np.stack((values,extra),axis=2).reshape(len(sites),16)
        angles = sorted(angles+mid["midpoint_angles_deg"])
        hashes["midpoints_sha256"] = hashlib.sha256(raw_mid).hexdigest()
    rows = []
    for threshold in (100,200,300):
        hits = values<=-threshold
        reference = hits.any(axis=1)
        for tray in range(4):
            held = np.array([s.startswith(f"bushing-{tray}-") for s in sites])
            training = hits[~held & reference]
            required = np.minimum(training.sum(axis=1),2 if redundant else 1)
            for size in range(len(angles)+1):
                candidates = np.array(list(combinations(range(len(angles)),size)),dtype=int)
                hit_counts = training.T[candidates].sum(axis=1)
                choices = candidates[(hit_counts>=required).all(axis=1)]
                if len(choices):
                    break
            # Break ties by increasing angular order before looking at held sites.
            def misses(choice):
                lost = held & reference & ~hits[:,choice].any(axis=1)
                return [sites[i] for i in np.flatnonzero(lost)]
            counts = [len(misses(c)) for c in choices]
            rows.append(dict(threshold_um=threshold,held_tray=tray,training_flags=len(training),
                             held_flags=int(reference[held].sum()),minimum_sets=len(choices),
                             chosen_deg=[angles[j] for j in choices[0]],
                             missed=misses(choices[0]),miss_range=[min(counts),max(counts)]))
            if redundant:
                controls = candidates[(hit_counts>=1).all(axis=1)]
                losses = (~hits[held & reference].T[controls].any(axis=1)).sum(axis=1)
                rows[-1].update(singleton_training_sites=int((required==1).sum()),
                                equal_size_single_cover_sets=len(controls),
                                equal_size_miss_histogram=np.bincount(losses,minlength=10).tolist())
    return dict(**hashes,rows=rows)


def matched_rotations(data):
    """Compare fixed grid rotations at each archived fold's direction count."""
    raw = (data/"workcell-web-400-redundant.json").read_bytes()
    archive = json.loads(raw)
    if archive!=tray_validation(data,dense=True,redundant=True):
        raise ValueError("Changed selection results")
    base = json.loads((data/"workcell-web-400-step-coverage.json").read_bytes())
    mid = json.loads((data/"workcell-web-400-midpoint-screen.json").read_bytes())
    values = np.stack((base["changes_um"],[r["midpoint_changes_um"] for r in mid["rows"]]),
                      axis=2).reshape(len(base["sites"]),16)
    rows = []
    for fold in archive["rows"]:
        k = len(fold["chosen_deg"])
        # Round to the nearest available angle, breaking exact ties upward.
        indices = (32*np.arange(k)+k)//(2*k)
        rotations = (indices+np.arange(16)[:,None])%16
        tray = fold["held_tray"]
        held = [site.startswith(f"bushing-{tray}-") for site in base["sites"]]
        hits = values[held]<=-fold["threshold_um"]
        counts = hits[:,rotations].any(axis=2).sum(axis=0)
        rows.append(dict(held_tray=tray,threshold_um=fold["threshold_um"],directions=k,
                         zero_phase_deg=(indices*22.5).tolist(),reference=fold["held_flags"],
                         selected=fold["held_flags"]-len(fold["missed"]),fixed_by_phase=counts.tolist()))
    return dict(redundant_sha256=hashlib.sha256(raw).hexdigest(),phase_deg=(np.arange(16)*22.5).tolist(),rows=rows)


def missed_losses(data):
    """Replay missed sites at 200 µm without selecting a phase from the outcomes."""
    raw = (data/"workcell-web-400-matched-rotations.json").read_bytes()
    matched = json.loads(raw)
    if matched!=matched_rotations(data):
        raise ValueError("Changed matched controls")
    plans = json.loads((data/"workcell-web-400-redundant.json").read_bytes())
    base = json.loads((data/"workcell-web-400-step-coverage.json").read_bytes())
    mid = json.loads((data/"workcell-web-400-midpoint-screen.json").read_bytes())
    angles = base["angles_deg"]+mid["midpoint_angles_deg"]
    sites = {site:dict(zip(angles,old+row["midpoint_changes_um"],strict=True))
             for site,old,row in zip(base["sites"],base["changes_um"],mid["rows"],strict=True)}
    rows = []
    for phase in [None]+matched["phase_deg"]:
        misses = []
        for fold,control in zip(plans["rows"],matched["rows"],strict=True):
            if fold["threshold_um"]!=200:
                continue
            selected = fold["chosen_deg"] if phase is None else [(a+phase)%360 for a in control["zero_phase_deg"]]
            for site,changes in sites.items():
                if not site.startswith(f'bushing-{fold["held_tray"]}-'):
                    continue
                worst = min(changes,key=changes.get)
                observed = min(selected,key=changes.get)
                if changes[worst]<=-200<changes[observed]:
                    misses.append(dict(site=site,reference_deg=worst,reference_loss_um=-changes[worst],
                                       sampled_deg=observed,sampled_loss_um=-changes[observed]))
        misses.sort(key=lambda r:-r["reference_loss_um"])
        rows.append(dict(pattern="selected" if phase is None else "uniform",phase_deg=phase,misses=misses))
    return dict(matched_sha256=hashlib.sha256(raw).hexdigest(),threshold_um=200,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--loss-screen",action="store_true",help="Compare fixed and eight-direction step losses")
    parser.add_argument("--tray-validation",action="store_true",help="Hold out each tray when selecting directions")
    parser.add_argument("--dense-trays",action="store_true",help="Select and score directions on the sixteen-angle grid")
    parser.add_argument("--redundant",action="store_true",help="Require two training hits wherever available on the sixteen-angle grid")
    parser.add_argument("--matched-rotations",action="store_true",help="Compare near-uniform patterns at the same direction counts")
    parser.add_argument("--missed-losses",action="store_true",help="List reference and sampled losses for missed sites")
    args = parser.parse_args()
    run = tray_validation if args.tray_validation else loss_screen if args.loss_screen else compare
    data = Path("docs/physical_ai")
    if args.missed_losses:
        report = missed_losses(data)
    elif args.matched_rotations:
        report = matched_rotations(data)
    elif args.dense_trays or args.redundant:
        report = tray_validation(data,dense=True,redundant=args.redundant)
    else:
        report = run(data)
    print(json.dumps(report,indent=2,allow_nan=False))
