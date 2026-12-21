"""Select minimum shown forearm mass among two archived development detours."""
import argparse
import json
import math

from . import embodiment_behavior_clone_detour_structure as structure

SOURCES = {
    "structure": ("embodiment-behavior-clone-detour-structure-v1.json",
                  "60030188283fba65f25964a6f0c7e06a448a5bd69e282c5853a6d11be57165be"),
    "response": ("embodiment-behavior-clone-detour-response-v1.json",
                 "c604272e60589b776c0f7725e652066b6ef819570d8b048b82bbf49b1607c897"),
    "timing": structure.SOURCE,
    "deadline": structure.SOURCES["destination"],
}
DEFAULT_CAPS = dict(forearm_mass_kg=.30, elapsed_s=4.2, peak_stress_pa=200000., tip_displacement_m=.65e-6)


def roster():
    src={k:structure.fb.dynamics.load(*s) for k,s in SOURCES.items()}
    if src["timing"]["source_sha256"]!=SOURCES["deadline"][1]:
        raise ValueError("Destination deadline lineage mismatch")
    designs={}
    for name in ("2mm","3mm"):
        static=src["structure"]["cases"][name]
        initial=src["deadline"]["cases"][name]
        final=initial if initial["release_eligible"] else src["timing"]["extended_3mm"]
        if not final["release_eligible"]:
            raise ValueError("Missing completed detour")
        stages=final["elapsed_ticks_by_stage"]
        elapsed=sum(stages.values())/src["timing"]["controller_hz"]
        if elapsed!=static["elapsed_detour_s"]:
            raise ValueError("Inconsistent clocks")
        response=src["response"]["cases"][name]
        peaks={}
        for metric,reference in (("peak_stress_pa","peak_root_normal_stress_pa"),("tip_displacement_m","forearm_tip_deflection_m")):
            witness=static["peak_witnesses"][reference]
            choices=[dict(value=witness[reference],stage=witness["stage"],tick=witness["elapsed_tick"],clock="cycle_48_hz_gravity")]
            for leg,record in response.items():
                sample=record["samples"][record["peak_substeps"]["effective"][metric]]
                choices.append(dict(value=sample["effective"][metric],stage=leg,tick=sample["substep"],clock="leg_192_hz_gravity_plus_inertia"))
            peaks[metric]=max(choices,key=lambda r:r["value"])
        designs[name]=dict(forearm_mass_kg=static["forearm_mass_kg"],elapsed_s=elapsed,
            peak_stress_pa=peaks["peak_stress_pa"]["value"],tip_displacement_m=peaks["tip_displacement_m"]["value"],
            peak_witnesses=peaks,hold_ticks={k:stages[k] for k in ("first_hold","destination_hold")},
            original_statuses=[initial["first_hold_original_status"],initial["status"]],
            strict=initial["first_hold_original_status"]=="released" and initial["release_eligible"],
            extended=final["release_eligible"])
    return designs


def select(designs,deadline,caps):
    if deadline not in ("strict","extended") or set(caps)!=set(DEFAULT_CAPS):
        raise ValueError("Expected a registered deadline and all four caps")
    if any(isinstance(v,bool) or not math.isfinite(v) or v<0 for v in caps.values()):
        raise ValueError("Caps must be finite and nonnegative")
    if set(designs)!={"2mm","3mm"}:
        raise ValueError("Incomplete comparison")
    checks={}
    for name,row in designs.items():
        margins={}
        for key,cap in caps.items():
            value=row.get(key)
            margins[key]=cap-value if type(value) in (int,float) and math.isfinite(value) and value>=0 else None
        failures=[k for k,m in margins.items() if m is None or m<0]
        if row.get(deadline) is not True:
            failures.append("hold_deadline")
        checks[name]=dict(margins=margins,failed=failures)
    passing=[n for n in designs if not checks[n]["failed"]]
    best=min((designs[n]["forearm_mass_kg"] for n in passing),default=None)
    return dict(deadline=deadline,caps=caps,checks=checks,qualified=passing,
                selected=[n for n in passing if designs[n]["forearm_mass_kg"]==best],
                status="selected" if passing else "no_feasible_design")


def study():
    designs=roster()
    examples={}
    for label,caps in (("broad",DEFAULT_CAPS),("lower_stress",dict(DEFAULT_CAPS,peak_stress_pa=150000.)),
                       ("lower_mass_and_stress",dict(DEFAULT_CAPS,forearm_mass_kg=.20,peak_stress_pa=150000.))):
        examples[label]={d:select(designs,d,caps) for d in ("strict","extended")}
    return structure.fb.bc.seal(dict(schema="daedalus.bc_detour_selection.v1",designs=designs,examples=examples,
        source_sha256={k:v[1] for k,v in SOURCES.items()},scope="Minimum forearm mass, inclusive caps, all mass ties retained. "
        "Strict requires both original 72-command hold deadlines; extended permits the recorded 24 additional commands per hold. "
        "Elapsed time is the completed route. Conservative screening maxima pool the full-route 48 Hz gravity estimates "
        "and 192 Hz instantaneous moving-leg responses. Tip means the forearm end. Caps are illustrative engineering "
        "queries; material allowables, vibration and between-sample extrema are unassessed."))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deadline",choices=("strict","extended"))
    for key in DEFAULT_CAPS:
        parser.add_argument("--"+key.replace("_","-"),type=float)
    args=vars(parser.parse_args())
    deadline=args.pop("deadline")
    if deadline is None and any(v is not None for v in args.values()):
        parser.error("Provide --deadline when setting caps")
    try:
        result=study() if deadline is None else select(roster(),deadline,{k:DEFAULT_CAPS[k] if v is None else v for k,v in args.items()})
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result,indent=2,sort_keys=True,allow_nan=False))
