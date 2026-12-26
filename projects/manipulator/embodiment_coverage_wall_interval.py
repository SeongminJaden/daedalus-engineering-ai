"""Section choice under an illustrative inward-wall deviation at unchanged root wrenches."""
import hashlib
import json
import math

from . import embodiment_coverage_budget_transfer as prior

OFFSETS_MM = (-.10, 0., .10)
DONORS = ("embodiment-light-guide-intermediate-v1.json", "embodiment-light-guide-aspect-v1.json")


def section_terms(w,h,t):
    if not all(math.isfinite(x) and x>0 for x in (w,h,t)) or 2*t >= min(w,h):
        raise ValueError("Invalid hollow rectangle")
    wi,hi = w-2*t,h-2*t
    return (w*h-wi*hi, (w*h**3-wi*hi**3)/12, (h*w**3-hi*wi**3)/12)


def variants(donor,identity,offsets):
    props = donor["properties"]["beam"]
    sec = props["section"]
    w,h,t = (sec[k] for k in ("outer_width_m","outer_height_m","wall_thickness_m"))
    base = section_terms(w,h,t)
    mass = identity["identity"]["mass_kg"]
    if (donor["identity"] != identity["identity"] or donor["properties"]["design_sha256"] != donor["identity"]["arm_sha256"]
            or not math.isclose(base[0]*props["length_m"]*2700.,props["mass_kg"],rel_tol=1e-10)
            or not math.isclose(base[1]*props["modulus_pa"],props["ei_z_nm2"],rel_tol=1e-10)
            or not math.isclose(base[2]*props["modulus_pa"],props["ei_y_nm2"],rel_tol=1e-10)):
        raise ValueError("Design geometry or mass parity failed")
    result = []
    for mm in offsets:
        revised = section_terms(w,h,t+mm/1000)
        ratios = [a/b for a,b in zip(base,revised,strict=True)]
        result.append(dict(offset_mm=mm,wall_mm=t*1000+mm,mass_kg=mass+props["mass_kg"]*(revised[0]/base[0]-1),
                           stress_factor=[min(ratios),max(ratios)]))
    return result


def assess(mark,variants,caps):
    cases = []
    observed = mark["metrics"]
    for v in variants:
        stress = None if observed is None else [observed["stress_pa"]*x for x in v["stress_factor"]]
        if v["mass_kg"] > caps["mass_kg"]:
            status = "mass_exceeds"
        elif observed is None:
            status = "policy_abstained" if mark["status"]=="abstained" else "unknown"
        elif stress[0] > caps["stress_pa"]:
            status = "fixed_load_stress_exceeds"
        elif stress[1] > caps["stress_pa"]:
            status = "fixed_load_stress_uncertain"
        elif mark["passed"] is not True or mark["allowed"] is not True or observed["requested_nm"] > caps["requested_nm"]:
            status = "nominal_gate_or_torque_failed"
        else:
            status = "passes_screen"
        cases.append(dict(**v,status=status,stress_pa=stress,changed_plant_requested_nm=None if v["offset_mm"] else
                          (observed["requested_nm"] if observed else None)))
    return dict(index=mark["index"], status=mark["status"],trace_sha256=mark["trace_sha256"],cases=cases,
                conditional_pass=all(c["status"]=="passes_screen" for c in cases))


def audit(required_marks=1,caps=None,offsets=OFFSETS_MM):
    caps = prior.DEFAULT_CAPS if caps is None else caps
    if not offsets or 0 not in offsets or len(set(offsets)) != len(offsets):
        raise ValueError("Distinct offsets including nominal required")
    data = prior.read_verified()
    designs = data["designs"]
    vs = {}
    for s,name in zip(prior.SECTIONS,DONORS,strict=True):
        raw = prior.SOURCE.with_name(name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != data["sources"][name]:
            raise ValueError("Changed section donor")
        vs[s] = variants(json.loads(raw),designs[s],offsets)
    dev = [r for r in data["rows"] if r["family"]=="guide_rail" and r["index"]<required_marks]
    nominal = prior.select(dev,designs,caps,required_marks,dict(policy_sha256=data["protocol"]["policy_sha256"],
                           native_models=data["native_models"]))
    scores = {s:[assess(r,vs[s],caps) for r in dev if r["section"]==s] for s in prior.SECTIONS}
    feasible = sorted((s for s in prior.SECTIONS if all(m["conditional_pass"] for m in scores[s])),
                      key=lambda s:(max(v["mass_kg"] for v in vs[s]),s))
    chosen = next(iter(feasible),None)
    body = dict(nominal_receipt=nominal,offsets_mm=offsets,development=scores,feasible=feasible,selected=chosen,
                objective="minimum worst modeled mass among sections passing every fixed-wrench screen")
    decision = dict(body=body,sha256=prior.digest(body))
    transfers = {}
    for family in prior.TRANSFER:
        rows = [r for r in data["rows"] if r["family"]==family]
        prior.group(rows,designs,caps,family,range(2))
        marks = [assess(r,vs[chosen],caps) for r in rows if r["section"]==chosen] if chosen else None
        transfers[family] = dict(marks=marks,conditional_complete=all(m["conditional_pass"] for m in marks) if marks else None)
    return dict(schema="daedalus.coverage_wall_interval.v1", sources={prior.SOURCE.name:prior.SOURCE_SHA,
                **{k:data["sources"][k] for k in DONORS}},variants=vs,decision=decision,transfer=transfers,
                changed_plant_closed_loop=None,scope="Illustrative sampled wall offsets at unchanged outer dimensions. "
                "For a fixed root wrench the maximum absolute corner stress is the sum of absolute axial and biaxial contributions. "
                "Its ratio is between the smallest and largest nominal/revised area or second-moment ratios. Changed inertia, "
                "wrench, torque, tracking and coverage remain unmeasured. Transfer fixtures are reused.")


if __name__ == "__main__":
    print(prior.encoded(audit()),end="")
