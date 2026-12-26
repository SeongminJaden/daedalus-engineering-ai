"""Compare nominal-only and two-payload wall decisions on the same ordered, commissioned task."""
import hashlib
import json

from . import embodiment_triangular_fixture_decision as fixture

DIRECTORY=fixture.DIRECTORY
ARCHIVE=DIRECTORY/"embodiment-raised-triangle-payload-choice-v1.json"
PINS={"raised-triangle-16":"3bee890b0a7e9971a482d9ab019e7a13f9e3e1b5593e81456aef5f81d472c810",
      "raised-triangle-loaded":"cd1dca07e658f87c42601b0fabe9fa6f4b6ab797c23765d4ad0a82bd5e436e51",
      "triangular-gauge-choice":fixture.PINS["triangular-gauge-choice"]}
REGISTERED=dict(mass_kg=1.35,requested_nm=4.,stress_pa=100000.,tracking_m=.001)
CONTEXTS={"registered":REGISTERED,"stress_reserve":dict(REGISTERED,stress_pa=95000.),
          "torque_reserve":dict(REGISTERED,requested_nm=3.7),"mass_reserve":dict(REGISTERED,mass_kg=1.30),
          "tracking_reserve":dict(REGISTERED,tracking_m=.00095),
          "mass_plus_stress":dict(REGISTERED,mass_kg=1.30,stress_pa=95000.)}


def load(name):
    data=(DIRECTORY/f"embodiment-{name}-v1.json").read_bytes()
    if hashlib.sha256(data).hexdigest()!=PINS[name]:
        raise ValueError("Wrong archive hash")
    return json.loads(data)


def summarize(legs,start,order,ticks):
    state=start
    rows=[]
    for site,leg in zip(order,legs,strict=True):
        if leg["start"]!=state or leg.get("site",site)!=site:
            raise ValueError("Unpaired handoff or site")
        run=leg["run"]
        metrics=None
        state=None
        if run is not None:
            trace=run["trace"]
            keys=("q_rad","qd_rad_s","reference_q_rad")
            if (fixture.digest(trace)!=run["trace_sha256"] or {k:trace[0][k] for k in keys}!=leg["start"]
                    or set(leg["gates"])!={"stock","completed","tracking","unclipped","displacement_m","stress_pa"}
                    or run["ticks"]!=ticks or any(run["checks"][k]!=v for k,v in leg["gates"].items())
                    or (leg["status"]=="passed")!=all(leg["gates"].values())):
                raise ValueError("Trace, clock or gate mismatch")
            metrics=dict(requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],
                         tracking_m=trace[-1]["error_m"],displacement_m=run["displacement_m"],
                         clearance_mm=run["min_gap_mm"],clipped_commands=run["clipped_commands"])
            if leg["status"]=="passed":
                state={k:trace[-1][k] for k in keys}
        elif leg["status"]=="passed":
            raise ValueError("Passing leg without trace")
        rows.append(dict(site=site,goal_m=leg["goal_m"],status=leg["status"],gates=leg["gates"],metrics=metrics,
                         trace_sha256=run["trace_sha256"] if run else None))
    return rows


def assess(design,loads,caps):
    failures=[]
    missing=[]
    peaks={"mass_kg":design["mass_kg"]}
    witnesses={}
    for load in loads:
        rows=design["loads"].get(load,[])
        for i in range(3):
            key=f"{load}g/leg{i+1}"
            if i>=len(rows):
                missing.append(key)
                continue
            row=rows[i]
            if row["status"] not in ("passed","unassessed"):
                failures.append(key+"/"+row["status"])
            if row["metrics"] is None:
                missing.append(key)
                continue
            for metric in ("requested_nm","stress_pa","tracking_m"):
                x=row["metrics"][metric]
                if x is None:
                    missing.append(key+"/"+metric)
                elif metric not in peaks or x>peaks[metric]:
                    peaks[metric]=x
                    witnesses[metric]=key
    margins={m:c-peaks[m] if m in peaks else None for m,c in caps.items()}
    failures.extend(m for m,v in margins.items() if v is not None and v<0)
    return dict(status="failed" if failures else "unassessed" if missing else "passed",
                margins=margins,observed_peaks=peaks,witnesses=witnesses,missing=missing,failures=failures)


def choose(designs,loads,caps):
    scores={w:assess(d,loads,caps) for w,d in designs.items()}
    feasible=[w for w,r in scores.items() if r["status"]=="passed"]
    return dict(scores=scores,feasible=feasible,selected=min(feasible,key=lambda w:(designs[w]["mass_kg"],w),default=None))


def audit():
    base,changed,mass=(load(n) for n in PINS)
    if (changed["source_sha256"]!=PINS["raised-triangle-16"] or
            any(base[k]!=changed[k] for k in ("model_sha256","limits","plant_hz","controller_hz","zero_based_order","exclusion_sha256"))
            or base["model_sha256"]!=mass["model_sha256"] or base["zero_based_order"]!=[0,2,1]
            or (changed["control_payload_kg"],changed["payload_kg"])!=(.125,.150)):
        raise ValueError("Task, clock, load or controller mismatch")
    designs={}
    order=base["zero_based_order"]
    for w,b in base["routes"].items():
        h=changed["routes"][w]
        m=mass["gauges"][w]
        if (b["design_sha256"]!=h["design_sha256"] or b["design_sha256"]!=m["geometry"]["design_sha256"]
            or b["schedules"]["16"]!=h["baseline_125g"] or b["start_sha256"]!=h["control_task_start_sha256"]):
            raise ValueError("Design or control mismatch")
        starts=[b["replayed_legs"][0]["start"],h["own_task_start"]]
        if fixture.digest(starts[0])!=b["start_sha256"]:
            raise ValueError("Incorrect nominal route release")
        loads={load:summarize(legs,state,order,16) for load,legs,state in
               zip(("125","150"),(b["replayed_legs"],h["legs"]),starts,strict=True)}
        if [r["goal_m"] for r in loads["125"]]!=[r["goal_m"] for r in loads["150"]]:
            raise ValueError("Mismatched Cartesian goals")
        designs[w]=dict(mass_kg=m["combined_mass_kg"],design_sha256=b["design_sha256"],loads=loads,
                        start_sha256={k:fixture.digest(s) for k,s in zip(("125","150"),starts)})
    contexts={}
    for name,caps in CONTEXTS.items():
        nominal=choose(designs,["125"],caps)
        w=nominal["selected"]
        contexts[name]=dict(caps=caps,nominal=nominal,nominal_choice_on_150g=assess(designs[w],["150"],caps) if w else None,
                            robust=choose(designs,["125","150"],caps))
    return dict(schema="daedalus.raised_triangle_payload_choice.v1",sources=PINS,development_reuse=True,
                model_sha256=base["model_sha256"],fixture_sha256=base["fixture_seal_sha256"],original_limits=base["limits"],
                order=order,ticks_per_leg=16,designs=designs,contexts=contexts)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
