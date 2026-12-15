"""Check whether a height gate identifies the right bushing during a hinge sweep."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_hinge_datum import replay
from scripts.measure_roller_visibility import first_hits


def track(path, angles):
    vertices, end = replay(path)
    pivot = trimesh.load_scene(path, process=False).graph["hinge"][0]
    np.testing.assert_allclose(pivot[:3,:3], np.eye(3), atol=1e-9)
    tip = vertices[np.isclose(vertices[:,0], vertices[:,0].max())].mean(axis=0)
    x, z = (tip-pivot[:3,3])[:2]
    c, s = np.cos(angles), np.sin(angles)
    centers = np.column_stack((c*x-s*z, s*x+c*z)) + pivot[:2,3]
    np.testing.assert_allclose(centers[-1], end[:2]/1000, atol=1e-9)
    return centers + [.145, -.620]


def classify(height, owners):
    target = (owners == "bushing-1-4").all(axis=1)
    accepted = (np.abs(height-.787) <= .0005).all(axis=1)
    wrong = accepted & ~target
    return dict(all_target=int(target.sum()), accepted=int(accepted.sum()),
                false_accepts=int(wrong.sum()), rejected_target=int((target & ~accepted).sum()),
                wrong_parts=sorted(set(owners[wrong].ravel())-{"bushing-1-4"}))


def alignment_limits(samples):
    """First failed installation in each direction, ordered by displacement."""
    rows = []
    for cell in ("workcell.glb", "decoded.glb"):
        for sign in (-1,1):
            runs = sorted((r for r in samples if r["cell"]==cell and sign*r["offset_mm"]>=0),
                          key=lambda r:abs(r["offset_mm"]))
            if runs[0]["offset_mm"]!=0 or runs[0]["first_failure_deg"] is not None:
                raise ValueError("Expected a passing restored pivot")
            index = next((i for i,r in enumerate(runs) if r["first_failure_deg"] is not None),None)
            rows.append(dict(cell=cell,direction=sign,
                             last_initial_pass_mm=runs[index-1 if index else -1]["offset_mm"],
                             first_failure=runs[index] if index else None))
    return rows


def depth_margins(source, exported):
    """Worst-case independent depth errors at fixed, corresponding rays, in mm."""
    slack = .5-np.abs(source).max(axis=1)
    excess = np.abs(exported).max(axis=1)-.5
    margin = np.minimum(slack,excess)
    best = int(margin.argmax())
    rows = []
    for bound in (0,.001,.005,.010,.020,.025,.050,.100):
        # Apply the perturbation before comparing against the inclusive height gate.
        keep = (np.abs(source).max(axis=1)+bound<=.5) & (np.abs(exported).max(axis=1)-bound>.5)
        rows.append(dict(bound_mm=bound,protected_stops=int(keep.sum())))
    return dict(counts=rows,best_index=best,source_slack_mm=float(slack[best]),
                export_excess_mm=float(excess[best]),margin_mm=float(margin[best]),
                source_errors_mm=source[best].tolist(),export_errors_mm=exported[best].tolist())


def registration_counts(source, exported, shifts):
    """Compare the same rigid XZ translation on the two nine-ray footprints."""
    from scipy.ndimage import minimum_filter

    radius = np.abs(shifts).max(axis=1)
    s = np.abs(source).max(axis=1)
    e = np.abs(exported).max(axis=1)
    rows = []
    for bound in (0, .025, .050):
        protected = (s+bound<=.5) & (e-bound>.5)
        first = int(np.flatnonzero(~protected)[radius[~protected].argmin()]) if not protected.all() else None
        # Require every site in a ±50 µm square, including its boundary.
        width = len(np.unique(shifts[:,0]))
        valid = minimum_filter(protected.reshape(width,width),size=21,mode="constant",cval=0)
        candidates = shifts[valid.ravel()]
        nearest = candidates[np.argmin((candidates**2).sum(axis=1))].tolist() if len(candidates) else None
        rows.append(dict(depth_bound_mm=bound,protected=int(protected.sum()),
                         nearest_center_for_50um_square_um=nearest,
                         first_lost_shift_um=shifts[first].tolist() if first is not None else None,
                         square_counts=[dict(half_width_um=h,total=int((radius<=h).sum()),
                                             protected=int((protected & (radius<=h)).sum()))
                                        for h in (0,10,25,50,100,200)]))
    return rows


def probe(scene, centers, grid):
    x,z = (centers[:,None,:]+grid).transpose(2,0,1)
    parts = []
    for mesh in scene.dump():
        lo,hi = mesh.bounds
        if hi[0]>=x.min() and lo[0]<=x.max() and hi[2]>=z.min() and lo[2]<=z.max():
            parts.append((mesh.metadata["name"],mesh))
    height,owners = first_hits(parts,1,1,x,z)
    return height,owners


def independent_counts(source, exported, bound=.025):
    """Pair independent shifts. Each row contains signed depth errors in mm."""
    source_ok = (np.abs(source).max(axis=1)+bound<=.5)
    bad = (np.abs(exported)-bound>.5).sum(axis=1)
    return dict(pairs=len(source)*len(exported),source_passes=int(source_ok.sum()),
                minimum_bad_rays=int(bad.min()),
                protected_pairs_by_missing_rays=[int(source_ok.sum())*int((bad>loss).sum())
                                                 for loss in (0,1,2)])


def inspection_layouts():
    """Keep four corners and the center. Replace two edge midpoints."""
    regular = np.array([(x,z) for x in (-1000,0,1000) for z in (-1000,0,1000)])
    focused = regular.copy()
    focused[[3,5]] = [[850,25],[925,25]]
    return {"regular":regular,"focused":focused}


def diagonal_square(points):
    """Attain the diameter bound when a farthest pair can form a square diagonal."""
    if len(points)<2:
        return 0.
    delta = points[:,None,:]-points
    distances = np.sum(delta**2,axis=2)
    i,j = np.unravel_index(distances.argmax(),distances.shape)
    d = delta[i,j]
    # In coordinates along and across the diagonal, the square is an L1 ball.
    centered = 2*points-points[i]-points[j]
    if np.any(np.abs(centered@d)+np.abs(centered@[-d[1],d[0]])>distances[i,j]):
        raise ValueError("Diameter lower bound is not certified for this layout")
    return float(np.sqrt(distances[i,j]/2))


def mask_widths(source, exported, offsets, bound=.025, *, rotated=False):
    """Smallest closed axis-aligned square covering every reliable export outlier."""
    if np.any(np.abs(source)+bound>.5):
        raise ValueError("Source no longer passes for every depth error")
    widths = []
    for errors in exported:
        points = offsets[np.abs(errors)-bound>.5]
        width = int(np.ptp(points,axis=0).max()) if len(points) else 0
        widths.append(diagonal_square(points) if rotated else width)
    return dict(minimum_width_um=min(widths),maximum_width_um=max(widths),
                protected_shifts={str(w):sum(v>w for v in widths) for w in (100,150,200,300,400)})


def spot_average(depth, radius):
    """Separable trapezoidal integral over square spots, with no padding."""
    if not radius:
        return depth
    weights = np.ones(2*radius+1)
    weights[[0,-1]] = .5
    for axis in (0,1):
        windows = np.lib.stride_tricks.sliding_window_view(depth,len(weights),axis=axis)
        depth = windows @ (weights/(2*radius))
    return depth


def clipped_spots(field, offsets, stride, strip):
    """Average the exposed area of 80 µm spots outside an opaque vertical strip."""
    step = 2.5*stride
    # Field coordinates span ±130 µm. The first spot starts at −90 µm.
    depth = field[::stride,::stride]
    cells = (depth[:-1,:-1]+depth[1:,:-1]+depth[:-1,1:]+depth[1:,1:])/4
    count = int(80/step)
    starts = np.arange(21)*int(5/step)+int(40/step)
    x = offsets[:,0,None]-40+(np.arange(count)+.5)*step
    visible = np.abs(x-1075)>=strip/2
    keep = visible.sum(axis=1)>=count/2
    if not keep.any():
        raise ValueError("All spots masked")
    cells = cells[:,:,keep]
    summed = np.pad(cells.cumsum(axis=1),((0,0),(1,0),(0,0)))
    columns = (summed[:,starts+count]-summed[:,starts])/count
    windows = np.lib.stride_tricks.sliding_window_view(columns,count,axis=0)[starts]
    result = (windows*visible[keep]).sum(axis=-1)/visible[keep].sum(axis=1)
    return result.reshape(441,-1),visible.mean(axis=1).tolist()


def spot_scan(scene, center, offsets, partial=False):
    # A shared lattice around each ray supports 441 shifts and both quadrature steps.
    widths = (0,20,40,80,120,160)
    padding = max(widths)//2
    extent = 50+padding
    grid = np.arange(-extent,extent+1,2.5)
    sites = center+np.array([(x,z) for x in grid for z in grid])*1e-6
    depth,owners = probe(scene,sites,offsets*1e-6)
    if not np.isfinite(depth).all() or not (owners=="bushing-1-4").all():
        raise ValueError("Unexpected target in sensor footprint")
    field = ((depth-.787)*1000).reshape(len(grid),len(grid),len(offsets))
    results = {}
    if partial:
        for strip in (0,370,390,410,430,450,470):
            for stride in (2,1):
                results[strip,stride*2.5] = clipped_spots(field,offsets,stride,strip)
        return results
    for width in widths:
        for stride in (2,1):
            radius = int(width/(5*stride))
            averaged = spot_average(field[::stride,::stride],radius)
            step = stride*2.5
            start = int(padding/step)-radius
            selection = slice(start,start+int(100/step)+1,int(5/step))
            results[width,step] = averaged[selection,selection].reshape(441,len(offsets))
    return results


def flat_reference(source, exported, visible, baseline, bound=.025):
    """Select flat sites on the unmasked source before comparing either scan."""
    flat = np.abs(baseline)<=.010
    intact = np.asarray(visible)==1
    selected = flat[np.asarray(visible)>=.5] & intact[np.asarray(visible)>=.5]
    if not selected.any():
        raise ValueError("No intact reference sites")
    reference = np.abs(source[:,selected])+bound
    full = np.abs(source)+bound
    candidate = np.abs(exported[:,selected])-bound
    source_ok = (reference<=.2).all(axis=1)
    counts = (candidate>.2).sum(axis=1)
    return dict(indices=np.flatnonzero(flat & intact).tolist(),source_upper_mm=float(reference.max()),
                all_returns_passes_at_200um=int((full<=.2).all(axis=1).sum()),
                all_returns_passes_at_500um=int((full<=.5).all(axis=1).sum()),
                minimum_outliers=int(counts.min()),source_passes=int(source_ok.sum()),
                protected_pairs_by_missing_rays=[int(source_ok.sum())*int((counts>loss).sum()) for loss in (0,1,2)])


def study(root, recovery=False, alignment=False, noise=False, registration=False, dropout=False, layout=False, square_mask=False, rotated=False, spot=False, partial=False, flat=False):
    partial = partial or flat
    spot = spot or partial
    rotated = rotated or spot
    square_mask = square_mask or rotated
    layout = layout or square_mask
    layouts = inspection_layouts()
    if square_mask:
        extended = layouts["focused"].copy()
        extended[5] = [1250,0]
        layouts["extended"] = extended
        if rotated:
            wider = extended.copy()
            wider[5] = [1300,0]
            layouts["wider"] = wider
    registration = registration or layout
    registration = registration or dropout
    noise = noise or registration
    prior = json.loads(Path("docs/physical_ai/hinge-web-413-workcell.json").read_text())
    def checked(folder, name):
        path = root/folder/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != prior["sha256"][name]:
            raise ValueError(f"Unexpected input {name}")
        return path

    angles = np.deg2rad(np.linspace(0, 90, 361))
    hinges = ["right-hinge.glb", "right-hinge.low.glb"]
    paths = [track(checked("hinge-datum-001", name), angles) for name in hinges]
    if recovery or alignment or noise:
        from tempfile import TemporaryDirectory
        from scripts.restore_hinge_datum import restore

        with TemporaryDirectory() as directory:
            restored = Path(directory)/"restored.glb"
            restore(*(checked("hinge-datum-001", name) for name in hinges), restored)
            digest = hashlib.sha256(restored.read_bytes()).hexdigest()
            expected = json.loads(Path("docs/physical_ai/hinge-web-413-restored.json").read_text())
            if digest != expected["sha256"][restored.name]:
                raise ValueError("Unexpected restored mesh")
            corrected = track(restored, angles)
        prior["sha256"][restored.name] = digest
        # Pivot translation d changes the rotated point by (I-R)d.
        displacement = np.column_stack((1-np.cos(angles), -np.sin(angles)))
        errors = (0, -5, 5, -10, 10, -20, 20)
        if alignment:
            errors = [i/10 for i in range(-50,51)]
        if noise:
            errors = (2,)
        hinges = [f"CAD {d:+} mm" for d in errors]
        paths = [corrected + displacement*d/1000 for d in errors]
    grid = np.array([(x,z) for x in (-1,0,1) for z in (-1,0,1)])*.001
    samples = []
    for cell in ("workcell.glb", "decoded.glb"):
        scene = trimesh.load_scene(checked("complex-workcell-001", cell), process=False)
        for index,(hinge, centers) in enumerate(zip(hinges, paths)):
            if registration:
                shifts = np.array([(x,z) for x in range(-200,201,5) for z in range(-200,201,5)])
                centers = centers[-1]+shifts*1e-6
            if spot:
                samples.append(spot_scan(scene,centers[len(centers)//2]+np.array([5,15])*1e-6,layouts["wider"],partial))
                continue
            if layout:
                mask = np.abs(shifts-[5,15]).max(axis=1)<=50
                # Midpoints of the 20 by 20 cells between the original sites.
                sites = centers[mask]
                midpoints = sites.reshape(21,21,2)[:-1,:-1].reshape(-1,2)+2.5e-6
                scans = {}
                for key,offsets in layouts.items():
                    height,owners = probe(scene,np.vstack((sites,midpoints)),offsets*1e-6)
                    if not np.isfinite(height).all() or not (owners=="bushing-1-4").all():
                        raise ValueError("Unexpected target in layout comparison")
                    scans[key] = (height-.787)*1000
                samples.append(scans)
                continue
            if dropout:
                scans = []
                for center in ([0,0],[5,15]):
                    mask = np.abs(shifts-center).max(axis=1)<=50
                    for side in (3,5,9):
                        axis = np.linspace(-.001,.001,side)
                        offsets = np.array([(a,b) for a in axis for b in axis])
                        height,owners = probe(scene,centers[mask],offsets)
                        if not np.isfinite(height).all() or not (owners=="bushing-1-4").all():
                            raise ValueError("Expected every ray on the inspected bushing")
                        scans.append((center,side,(height-.787)*1000))
                samples.append(scans)
                continue
            height,owners = probe(scene,centers,grid)
            if noise:
                if not np.isfinite(height).all() or not (owners=="bushing-1-4").all():
                    raise ValueError("Expected nine bushing hits at every stop")
                samples.append((height-.787)*1000)
                continue
            row = classify(height,owners)
            error = np.abs(height-.787).max(axis=1)*1000
            neighbor = (owners=="bushing-1-1").all(axis=1)
            row["neighbor_stops_deg"] = (np.flatnonzero(neighbor & (error<=.5))/4).tolist()
            row["best_neighbor_error_mm"] = float(error[neighbor].min()) if neighbor.any() else None
            row["closed_error_mm"] = float(error[0])
            hit = (owners=="bushing-1-4").all(axis=1)
            if alignment:
                failures = np.flatnonzero(~hit | (error>.5))
                first = int(failures[0]) if len(failures) else None
                samples.append(dict(cell=cell,offset_mm=errors[index],failed_stops=len(failures),
                                    first_failure_deg=first/4 if first is not None else None,
                                    target_hits=int((owners[first]=="bushing-1-4").sum()) if first is not None else None,
                                    max_error_mm=float(error[first]) if first is not None else None))
                continue
            row["first_loss_deg"] = float(np.flatnonzero(~hit)[0]/4) if not hit.all() else None
            row["missed_rays"] = int((~np.isfinite(height)).sum())
            samples.append(dict(cell=cell,hinge=hinge,**row))
    if partial:
        source,exported = samples
        rows = []
        for key,(values,visible) in source.items():
            if flat:
                unmasked = source[0,key[1]][0]
                baseline = unmasked[len(unmasked)//2]
                rows.append(dict(strip_width_um=key[0],step_um=key[1],flat_gate_mm=.010,height_gate_mm=.2,
                                 **flat_reference(values,exported[key][0],visible,baseline)))
                continue
            rows.append(dict(strip_width_um=key[0],step_um=key[1],visible_fractions=visible,
                             **independent_counts(values,exported[key][0])))
        return dict(sha256=prior["sha256"],angle_deg=90,offset_mm=2,center_um=[5,15],
                    offsets_um=layouts["wider"].tolist(),half_width_um=50,step_um=5,depth_bound_mm=.025,
                    spot_width_um=80,strip_center_x_um=1075,minimum_visible_fraction=.5,rows=rows)
    if spot:
        source,exported = samples
        rows = []
        for key,values in source.items():
            rows.append(dict(width_um=key[0],step_um=key[1],source_max_mm=float(np.abs(values).max()),
                             **independent_counts(values,exported[key])))
        return dict(sha256=prior["sha256"],angle_deg=90,offset_mm=2,center_um=[5,15],
                    offsets_um=layouts["wider"].tolist(),half_width_um=50,step_um=5,depth_bound_mm=.025,rows=rows)
    if layout:
        source,exported = samples
        rows = []
        for key,offsets in layouts.items():
            if square_mask:
                rows.append(dict(layout=key,offsets_um=offsets.tolist(),
                                 source_max_mm=float(np.abs(source[key]).max()),
                                 **mask_widths(source[key],exported[key],offsets,rotated=rotated)))
                continue
            errors = np.abs(exported[key])
            rows.append(dict(layout=key,offsets_um=offsets.tolist(),
                             maximum_source_error_mm=float(np.abs(source[key]).max()),
                             minimum_export_error_mm_by_ray=errors.min(axis=0).tolist(),
                             midpoint_counts=independent_counts(source[key][len(sites):],exported[key][len(sites):]),
                             **independent_counts(source[key][:len(sites)],exported[key][:len(sites)])))
        return dict(sha256=prior["sha256"],angle_deg=90,offset_mm=2,step_um=5,half_width_um=50,
                    center_um=[5,15],depth_bound_mm=.025,rows=rows)
    if dropout:
        rows = [dict(center_um=center,side=side,**independent_counts(source,exported))
                for (center,side,source),(_,_,exported) in zip(*samples)]
        return dict(sha256=prior["sha256"],angle_deg=90,offset_mm=2,step_um=5,half_width_um=50,
                    depth_bound_mm=.025,rows=rows)
    if registration:
        return dict(sha256=prior["sha256"],angle_deg=90,offset_mm=2,step_um=5,
                    rows=registration_counts(*samples,shifts))
    if noise:
        margins = depth_margins(*samples)
        return dict(sha256=prior["sha256"],step_deg=.25,stops=len(angles),offset_mm=2,
                    best_angle_deg=margins["best_index"]/4,**margins)
    if alignment:
        return dict(sha256=prior["sha256"],step_deg=.25,stops=len(angles),offset_step_mm=.1,
                    limits=alignment_limits(samples),samples=samples)
    return dict(sha256=prior["sha256"],step_deg=.25,stops=len(angles),samples=samples)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--flat",action="store_true",help="Test intact sites selected on the unmasked source")
    mode.add_argument("--partial",action="store_true",help="Clip finite spots with an opaque strip")
    mode.add_argument("--spot",action="store_true",help="Average depth over square sensor footprints")
    mode.add_argument("--rotated",action="store_true",help="Certify square occlusion at arbitrary rotation")
    mode.add_argument("--mask",dest="square_mask",action="store_true",help="Cover neighboring diagnostic rays with a square mask")
    mode.add_argument("--layout",action="store_true",help="Compare two nine-ray layouts under dropout")
    mode.add_argument("--dropout",action="store_true",help="Compare independent shifts and missing depth returns")
    mode.add_argument("--registration",action="store_true",help="Shift the nine-ray footprint at 90 degrees")
    mode.add_argument("--noise",action="store_true",help="Bound depth errors at +2 mm pivot displacement")
    mode.add_argument("--alignment",action="store_true",help="Scan axial pivot errors in 0.1 mm steps")
    mode.add_argument("--recovery",action="store_true",help="Rebase the hinge and perturb its X datum")
    print(json.dumps(study(Path("artifacts/beta"),**vars(parser.parse_args())),indent=2,allow_nan=False))
