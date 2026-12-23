"""Audit uniform E scaling on archived sampled cantilever extrema at fixed loads.

With section and applied wrench fixed, axial and bending corner stress depend only
on geometry and force/moment. Both bending rigidities scale with E, so both signed
transverse tip components divide by the same positive factor at every sample.
Peak locations therefore remain valid even though only the parent's peak witnesses
are stored. No mass, inertia, load, motion or material property is reidentified.
Deflection does not feed back into dynamics. Factors are illustrative scenarios.
"""
import json
import math
from . import embodiment_demo_pose_beam as beam

PARENT="embodiment-demo-pose-beam-v1.json"
SHA="f78f3f5137ebd3ea900805ef81b64f53b126076fd19d56adb138141714ae58d0"
FACTORS=(.9,1.,1.1)


def scaled(peaks,section,factor):
    if not math.isfinite(factor) or factor<=0:
        raise ValueError("Positive finite modulus factor required")
    if peaks is None:
        return None
    stress=peaks["peak_stress_pa"]
    tip=peaks["tip_displacement_m"]
    return dict(factor=factor,modulus_pa=section["modulus_pa"]*factor,
                peak_root_stress_pa=stress["peak_stress_pa"],stress_time_s=stress["time_s"],
                peak_tip_displacement_m=tip["tip_displacement_m"]/factor,tip_time_s=tip["time_s"],
                tip_local_m=[x/factor for x in tip["tip_local_m"]])


def study():
    parent=beam.payload.load(PARENT,SHA)
    cases=[]
    for case in parent["cases"]:
        results=[]
        for m,metrics in case["metrics_by_kg"].items():
            results.append(dict(mass_kg=float(m),count=metrics["count"],
                    source_response_trace_sha256=metrics["response_trace_sha256"],
                    scenarios=[scaled(metrics["peaks"],case["section"],k) for k in FACTORS]))
        cases.append(dict(change_m=case["change_m"],design_sha256=case["design_sha256"],
                          joint_records_sha256=case["joint_records_sha256"],section=case["section"],results=results))
    return dict(schema="daedalus.demo_pose_modulus.v1",scope=__doc__,sources={PARENT:SHA,**parent["sources"]},
                demo_id=parent["demo_id"],split=parent["split"],knots_sha256=parent["knots_sha256"],
                density_kg_m3=parent["density_kg_m3"],factors=FACTORS,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
