"""Screen actual physical load across the four online-compensated full detours."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_two_destination as route
from . import embodiment_behavior_clone_detour_revised_structure as beam
from . import embodiment_behavior_clone_detour_selection as selector

SOURCES={"outbound":route.ret.gain.SOURCE,"first_hold":route.ret.SOURCE,"inbound":route.SOURCE,
         "destination":("embodiment-behavior-clone-detour-two-destination-v1.json",
                        "bc4ef38a2ae751999203a102a0d54d79f56082aab687dbce6ba85334a11d2ec4")}


def run(wall):
    name=f"{wall}mm"
    data={stage:beam.fb.dynamics.load(*source)["cases"][name] for stage,source in SOURCES.items()}
    cases={}
    for key in ("225","275"):
        plant_mass=data["outbound"][key]["plant_payload_kg"]
        fitted=data["outbound"][key]["fit"]["estimate_kg"]
        dest=data["destination"][key]
        if (plant_mass!=int(key)/1000 or any(data[s][key]["plant_payload_kg"]!=plant_mass or
              data[s][key]["controller_payload_kg"]!=fitted for s in ("inbound","destination"))):
            raise ValueError("Changed physical load or fitted mass")
        stages={s:rows[key]["motion" if s in ("outbound","inbound") else "hold"] for s,rows in data.items()}
        if not dest["both_strict"]:
            raise ValueError("Missing completed strict route")
        result=beam.reconstruct(wall,stages,plant_mass)
        if result["elapsed_s"]!=dest["completed_time_s"]:
            raise ValueError("Mismatched cycle time")
        samples=result.pop("samples")
        peaks={metric:dict(substep=i,stage=next(s for s,r in result["stages"].items() if
              r["first_substep"]<=i<r["end_substep_exclusive"]),sample=samples[i]) for metric,i in result["peak_substeps"].items()}
        metrics={metric:w["sample"][metric] for metric,w in peaks.items()}
        cases[key]=dict(**result,plant_payload_kg=plant_mass,controller_payload_kg=fitted,
            sample_count=len(samples),peak_witnesses=peaks,metrics=dict(**metrics,forearm_mass_kg=result["forearm_mass_kg"],
                elapsed_s=result["elapsed_s"],strict=dest["both_strict"],extended=dest["both_strict"]))
    return cases


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    worst={name:{k:max(r["metrics"][k] for r in cases.values()) for k in selector.DEFAULT_CAPS}
           for name,cases in rows.items()}
    for name in worst:
        worst[name]["strict"]=all(r["metrics"]["strict"] for r in rows[name].values())
    rosters={key:{name:row[key]["metrics"] for name,row in rows.items()} for key in ("225","275")}
    rosters["both_payloads"]=worst
    screens={}
    for label,caps in (("broad",selector.DEFAULT_CAPS),("lower_stress",dict(selector.DEFAULT_CAPS,peak_stress_pa=150000.)),
                       ("lower_mass_and_stress",dict(selector.DEFAULT_CAPS,forearm_mass_kg=.20,peak_stress_pa=150000.))):
        screens[label]={key:selector.select(roster,"strict",caps) for key,roster in rosters.items()}
    return beam.fb.bc.seal(dict(schema="daedalus.bc_detour_two_structure.v1",source_sha256={k:s[1] for k,s in SOURCES.items()},
        cases=rows,screens=screens,plant_hz=192,controller_hz=48,scope="Actual TCP point load drives rigid dynamics "
        "and distributed beam loading. Every applied command is replayed, including both holds. Sampled instantaneous "
        "root normal stress and forearm-end bending. Illustrative caps, no vibration, intersample bounds or material qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
