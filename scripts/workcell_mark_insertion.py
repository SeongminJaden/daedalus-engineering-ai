"""Transfer sampled two-mark image residuals to vertical pin clearances."""
import json
import numpy as np

from scripts.workcell_mark_sampling import paired_errors
from scripts.workcell_ring_center import CONTACT_SHA256, JOB, ROSTER, load, planes, read

PARENT = "5a94ba51df3946d7434963ff6346a30d1587c1ec77ccbce2f655e195885d0f7a"


def displacement(errors, span, arms):
    """Fit a rigid pose, removing apparent scale changes from the measured baseline."""
    baseline = errors[:,1] - errors[:,0] + [span,0]
    length = np.linalg.norm(baseline,axis=1)
    if not np.isfinite(length).all() or np.any(length==0):
        raise ValueError("Unresolved mark direction")
    c,s = (baseline/length[:,None]).T
    rotation = np.array([[c,-s],[s,c]]).transpose(2,0,1)
    return errors.mean(axis=1)[:,None,:] + arms @ (rotation-np.eye(2)).transpose(0,2,1)


def fixture():
    contacts = json.loads(read("workcell-bore-contacts-v1.json", CONTACT_SHA256))
    layer = load(read("workcell-bushing-collision-v1.glb", contacts["collision_sha256"]))
    origin, normals, support = planes(next(iter(layer.geometry.values())))
    names = sorted(ROSTER)
    digest = json.loads(read("workcell-web-400.json", JOB))["geometry"]["source"]["sha256"]
    source = load(read("complex-workcell-001.glb", digest))
    points = np.array([source.geometry[k].bounds.mean(axis=0)[[0,2]] for k in names])
    offsets = points - np.array([layer.graph[k][0][[0,2],3] for k in names]) - origin
    trays = points.reshape(4,9,2)
    arms = (trays-trays.mean(axis=1,keepdims=True)).reshape(-1,2)
    return digest, names, arms, offsets, normals, support


def study():
    parent = json.loads(read("workcell-mark-sampling-400.json", PARENT))
    digest, names, arms, offsets, normals, support = fixture()
    cases = []
    for row in parent["cases"]:
        width, noise = row["width_px"], row["read_noise_counts"]
        phases, err = paired_errors(width, noise, parent["span_um"])
        accepted = np.linalg.norm(err,axis=2).max(axis=1)<=parent["tolerance_um"]
        if accepted.sum()!=row["pass_pairs"]:
            raise ValueError("Camera replay differs")
        commands = offsets + displacement(err*1e-6, parent["span_um"]*1e-6, arms)
        gaps = ((support-commands@normals.T).min(axis=2)-.00998)*1e6
        i,j = np.unravel_index(gaps.argmin(),gaps.shape)
        cases.append(dict(width_px=width, read_noise_counts=noise,
            accepted_phases=int(accepted.sum()), phases_with_contact=int((gaps<=0).any(axis=1).sum()),
            accepted_contacts=int((gaps[accepted]<=0).sum()), total_contacts=int((gaps<=0).sum()),
            worst=dict(gap_um=float(gaps[i,j]), name=names[j], phase_px=phases[i].tolist(),
                       mark_errors_um=err[i].tolist(), offset_m=commands[i,j].tolist())))
    return dict(schema="daedalus.workcell_mark_insertion.v1", parent_sha256=PARENT,
                contacts_sha256=CONTACT_SHA256, source_sha256=digest, decisions_per_case=len(names)*len(phases), cases=cases,
                scope="Identical synthetic camera residuals replayed on four trays per phase. "
                      "Rigid midpoint and direction fit. Vertical 19.960 mm pin, fixed source collision layer.")


if __name__=="__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
