"""Nominal beam-section stress screen for the stepped wrist load path."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_stepped_rib as step

SOURCE = ("embodiment-behavior-clone-detour-stepped-rib-v1.json",
          "f3203dd56e52fed3d7c026f2675944a563aa0eb556efe378e255f440bb11147d")
prior = step.hub.prior
LIMITS_PA = {"normal_pa":50e6, "transverse_shear_pa":.25e6}


def section(force, moment, center_mm, normal_axis, depth_mm, width_mm):
    """Uniform rectangular cut normal to x or y, width along z. Load applied at origin."""
    f = np.asarray(force)
    m = np.asarray(moment) + np.cross(-np.asarray(center_mm)*.001, f)
    transverse = 1-normal_axis
    d, b = depth_mm*.001, width_mm*.001
    area = d*b
    bending = 6*(abs(m[2])/(b*d*d) + abs(m[transverse])/(d*b*b))
    return dict(normal_pa=abs(f[normal_axis])/area+bending, bending_pa=bending,
                transverse_shear_pa=1.5*np.hypot(f[transverse],f[2])/area,
                torsion_nm=abs(m[normal_axis]), section_moment_nm=m.tolist())


def cuts(span):
    p = step.local_solids(span)
    for name in ("outer","inner_leg","axis_leg","connector"):
        x0,x1,y0,y1 = p[name]
        for end,y in (("bottom",y0),("top",y1)):
            yield name+"_"+end, [(x0+x1)/2,y,0.], 1, x1-x0
    # In the gap between leg footprints the full wrench traverses the horizontal ligament.
    _,_,y0,y1 = p["connector"]
    for tag,x in (("left",p["inner_leg"][1]),("right",p["axis_leg"][0])):
        yield "ligament_"+tag,[x,(y0+y1)/2,0.],0,y1-y0


def study():
    src = prior.fb.dynamics.load(*SOURCE)
    b = prior.fb.dynamics.load(*step.hub.SOURCE)
    parent = prior.fb.dynamics.load(*step.SOURCE)
    loads = prior.fb.dynamics.load(*prior.SOURCE)
    if src["bridge_sha256"] != step.hub.SOURCE[1] or src["source_sha256"] != step.SOURCE[1] or parent["source_sha256"] != step.hub.SOURCE[1]:
        raise ValueError("Bridge lineage mismatch")
    indexed = {(r["design_sha256"],tuple(r["channel_mm"])):r for r in b["rows"]}
    rows = []
    width = step.hub.bridge.RIB_WIDTH_MM
    for row in src["rows"]:
        data = {}
        ref = indexed[(row["design_sha256"],tuple(row["channel_mm"]))]
        for wall, old in (row["cases"] or {}).items():
            if not old["passes_sampled_external_and_mass"]:
                raise ValueError("Source geometry failed packaging")
            peaks = {}
            trials = []
            for index, site in enumerate(loads["sites"]):
                load = site["load"]
                tests = {name:section(load["distal_force_n"],load["distal_tip_moment_nm"],c,n,d,width)
                         for name,c,n,d in cuts(ref["cases"][wall]["rib_span_each_mm"])}
                worst = {}
                for key in (*LIMITS_PA,"torsion_nm"):
                    name = max(tests,key=lambda name:tests[name][key])
                    worst[key] = dict(value=tests[name][key],cut=name)
                    if key not in peaks or worst[key]["value"] > peaks[key]["value"]:
                        peaks[key] = dict(**worst[key],site=index)
                trials.append(dict(site=index,worst=worst,failed=[k for k,v in LIMITS_PA.items() if worst[k]["value"]>v]))
            data[wall] = dict(peaks=peaks, trials=trials,
                              passes_all_cases=all(not t["failed"] for t in trials))
        rows.append(dict(dimensions_mm=row["dimensions_mm"],channel_mm=row["channel_mm"],design_sha256=row["design_sha256"],
                         prior_failed=row["prior_failed"],previous_mass_failures=row["previous_mass_failures"],cases=data or None))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_rib_load.v1",source_sha256=SOURCE[1],
        load_source_sha256=prior.SOURCE[1], illustrative_limits_pa=LIMITS_PA, rows=rows,
        sites=[{k:s[k] for k in ("wall_mm","physical_payload_g","metric","substep","source_trace_sha256")} for s in loads["sites"]],
        scope="Single wrist rib clamped rigidly across its entire web seat, free elsewhere. Apply complete distal "
        "wrist force and couple in forearm axes at the wrist origin, including modeled TCP load. No parallel load path. "
        "Transport moment to each cut. Endpoint checks bound nominal section stress on constant-section segments "
        "because moment is affine along the segment. Absolute axial plus biaxial corner bending; transverse shear "
        "uses 1.5 times each rectangular-section mean component combined in quadrature. Torsion reported separately. "
        "Exploratory stress limits only. Excludes torsional shear, corner concentrations, bearing/contact, local web "
        "bending, rib self-load, vibration and strength validation. Eight original forearm response witnesses; maxima "
        "over an entire redesigned trajectory may occur elsewhere."))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
