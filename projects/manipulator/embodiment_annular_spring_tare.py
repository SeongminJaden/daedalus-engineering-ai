"""Two quantized sensor readings at a shared stationary bias; reuse equal-input replays."""
import json
import math
from decimal import Decimal, ROUND_HALF_UP
from types import SimpleNamespace

from . import embodiment_annular_spring_bias as bias_study


SOURCE = ("embodiment-annular-spring-bias-v1.json",
          "3b427c7c0a4acb9c95c906629122784faf6d53bbf24ea89e2b371efdab286597")
STEP = bias_study.calibration.RESOLUTION_NM
BOUND = Decimal(".02")


def observe(preload, bias):
    def quantize(raw):
        return int((raw/STEP).to_integral_value(rounding=ROUND_HALF_UP))
    tare = quantize(bias)
    loaded = quantize(preload+bias)
    return dict(bias_nm=str(bias), tare_counts=tare, loaded_counts=loaded, counts=loaded-tare)


def partition(preload):
    """Test both signed rounding ties and one point inside each constant-count interval."""
    if not preload.is_finite():
        raise ValueError("Invalid preload")
    cuts={-BOUND,BOUND}
    for offset in (Decimal(0),preload):
        for k in range(math.floor((offset-BOUND)/STEP)-1, math.ceil((offset+BOUND)/STEP)+1):
            edge=(Decimal(k)+Decimal(".5"))*STEP-offset
            if -BOUND < edge < BOUND:
                cuts.add(edge)
    ordered=sorted(cuts)
    samples=sorted(cuts|{(a+b)/2 for a,b in zip(ordered,ordered[1:])})
    return [observe(preload,b) for b in samples]


def matched(cases, factors, count):
    matches=[r for r in cases if tuple(r["factors"])==tuple(factors) and r["reading_counts"]==count]
    if len(matches)>1:
        raise ValueError("Ambiguous archived execution")
    return matches[0] if matches else None


def report(root=bias_study.previous.io.ROOT):
    previous=bias_study.previous
    io,arc=previous.io,previous.arc
    doc=io.read(root,*SOURCE)
    p=doc["plan"]
    ring=io.read(root,*previous.returning.ARC)
    first=ring["cases"]["145.462_mm"]
    seg=first["segments"][0]
    target=seg["run"]["trace"][-1]["reference_q_rad"]
    arms=arc.arms
    enc=arms.loaded.enc
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    nominal,prep=map(arms.io.pinned,(arms.loaded.source.AK70,src.parent.PREP))
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),nominal["plan"]["section_mm"])
    refs=(previous.returning.ARC,arms.loaded.source.AK70,src.parent.PREP)
    if (io.digest(p)!=doc["plan_sha256"] or any(doc["sources"][n]!=h for n,h in refs)
            or p["start_sha256"]!=io.digest(first["start"]) or p["reference_sha256"]!=seg["run"]["source_reference_sha256"]
            or p["goal_m"]!=seg["goal_m"] or p["design"]["arm_sha256"]!=geo.properties(arm)["design_sha256"]
            or prep["limits"]!=p["limits"] or p["observation"]["resolution_nm"]!=float(STEP) or not seg["endpoint"]["eligible"]):
        raise ValueError("Different archived plant, start, limits or segment")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    results=[]
    for factors in p["build_factors"]:
        plant=previous.Spring(*p["nominal_spring"],*factors)
        preload=Decimal(str(p["nominal_spring"][0]))*Decimal(str(factors[0]))
        witnesses=partition(preload)
        integers=[observe(preload,Decimal(str(b))) for b in p["sensor_bias_nm"]]
        counts=sorted({x["counts"] for x in witnesses})
        cases=[]
        for count in counts:
            donor=matched(doc["cases"],factors,count)
            if donor:
                run=donor["run"]
                origin="archived_identical_controller_and_plant"
            else:
                controller=bias_study.calibration.Controller(count,p["nominal_spring"][1])
                run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,first["start"],target,p["goal_m"],
                    p["duration_ticks"],p["design"]["inertia_kg_m2"],prep,mass=p["payload_kg"],
                    shoulder_spring=SimpleNamespace(nominal=controller.compensate,actual=plant.actual))
                origin="new_count_replay"
            checks,_=arc.advance(run,first["start"],target,p["caps"],p["design"]["mass_kg"])
            if run["source_reference_sha256"]!=p["reference_sha256"] or (donor and checks!=donor["checks"]):
                raise ValueError("Different trace reference or original gates")
            motor=[r["command"]["applied_nm"][1] for r in run["trace"] if r["command"]]
            rms=math.sqrt(math.fsum(t*t for t in motor)/len(motor))
            cases.append(dict(counts=count,origin=origin,trace_sha256=run["trace_sha256"],
                              run=None if donor else run,checks=checks,physical_pass=all(checks.values()),
                              endpoint_error_m=run["trace"][-1]["error_m"] if run["checks"]["completed"] else None,
                              shoulder_rms_nm=rms,segment_rms_pass=rms<=p["segment_rms_cap_nm"]))
        results.append(dict(factors=factors,prior_discrete_bias_observations=integers,
                       partition_witnesses=witnesses,reachable_counts=counts,
                       residual_preload_error_nm=[float(STEP*c-preload) for c in (min(counts),max(counts))],
                       executions=cases))
    return dict(schema="daedalus.annular-spring-tare.v1",sources=dict((SOURCE,*refs)),prior_plan_sha256=doc["plan_sha256"],
                bias_interval_nm=[-float(BOUND),float(BOUND)],resolution_nm=float(STEP),cases=results,
                scope="Independently quantize a truly unloaded sensor reading and a spring-only zero-angle reading, "
                      "both with the same unknown constant additive bias. Controller receives their count difference "
                      "and nominal stiffness only. Exact decimal thresholds, ties and interval interiors enumerate reachable "
                      "counts for these two fixed builds. No drift between readings, additional noise, tare load, changed "
                      "commissioning or longer sequence is assessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
