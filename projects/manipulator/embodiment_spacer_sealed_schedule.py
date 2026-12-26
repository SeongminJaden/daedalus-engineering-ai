"""Choose an evidenced mark duration on stepped fixtures before consulting spacer traces."""
import hashlib
import json
from . import embodiment_stepped_spacer_sealed_choice as split

paired=split.paired
TICKS=(12,16,20)
SCHEDULE_SHA="b12efb69d05538431f9a90b2047e1097730734735491248c7940d74eba88700c"
ARCHIVE=paired.DIRECTORY/"embodiment-spacer-sealed-schedule-v1.json"


def decide(scored,masses):
    options=[(tick,masses[wall],wall) for wall,by_tick in scored.items() for tick in TICKS
             if by_tick[str(tick)]["status"]=="feasible"]
    if not options:
        return None
    tick,_,wall=min(options)
    return dict(wall=wall,ticks=tick)


def freeze():
    original=split.freeze()
    evidence=original["receipt"]
    masses={w:c["mass_kg"] for w,c in evidence["candidates"].items()}
    contexts={}
    for name,c in evidence["choices"].items():
        scores={}
        for w,source in evidence["candidates"].items():
            unknown=paired.assess(dict(mass_kg=masses[w],rows={}),c["caps"],split.STEPPED[2:])
            scores[w]={str(t):c["scores"][w] if t==16 else unknown for t in TICKS}
        contexts[name]=dict(caps=c["caps"],scores=scores,choice=decide(scores,masses))
    body=dict(schema="stepped_mark_duration_decision.v1",source_receipt_sha256=original["sha256"],
              source_pins=evidence["sources"],development_family="stepped_datum_coupon",masses_kg=masses,
              protocol="Two fixed 24-tick keyed prerequisites, independent stepped marks, tested at 16 ticks only",
              options_ticks=TICKS,policy_sha256=evidence["policy_sha256"],payload_kg=evidence["payload_kg"],
              limits=evidence["limits"],identities={w:[c["design_sha256"],c["release_sha256"]]
              for w,c in evidence["candidates"].items()},contexts=contexts)
    return dict(body=body,sha256=split.digest(body))


def test_records(receipt):
    raw=(paired.DIRECTORY/"embodiment-spacer-paired-schedule-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SCHEDULE_SHA:
        raise ValueError("Spacer schedule archive mismatch")
    records=json.loads(raw)
    control=paired.load("spacer-grid-protocol")
    if (records["control_sha256"]!=paired.PINS["spacer-grid-protocol"] or records["fixture_seal"]!=control["pre_inference_seal_sha256"]
        or records["frozen_model_sha256"]!=receipt["policy_sha256"] or records["payload_kg"]!=receipt["payload_kg"]
        or records["limits"]!=receipt["limits"] or tuple(records["schedules"])!=TICKS):
        raise ValueError("Spacer protocol mismatch")
    data={}
    for wall,by_wall in records["outcomes"].items():
        base=control["outcomes"][wall]
        if receipt["identities"][wall]!=[by_wall["design_sha256"],split.digest(base["release"])]:
            raise ValueError("Unmatched simulated design or release")
        data[wall]={}
        for tick in TICKS:
            trial=by_wall["schedules"][str(tick)]
            legs=base["legs"] if tick==16 else trial["legs"]
            state=base["release"]
            rows={}
            for i,(leg,goal) in enumerate(zip(legs,records["goals_mm"],strict=True)):
                if leg["goal_m"]!=[v/1000 for v in goal]:
                    raise ValueError("Wrong evaluation mark")
                rows[f"spacer/{i}"],state=paired.observe(leg,state,tick,split.GATES)
            if trial["summary"]["traces"]!=[r["trace_sha256"] for r in rows.values()]:
                raise ValueError("Evaluation trace mismatch")
            data[wall][str(tick)]=dict(rows=rows,mass_kg=receipt["masses_kg"][wall])
    return data


def score(seal):
    body=seal["body"]
    if split.digest(body)!=seal["sha256"] or body["source_pins"]!={k:paired.PINS[k] for k in split.TRAIN}:
        raise ValueError("Invalid stepped decision seal")
    runs=test_records(body)
    outcomes={}
    for name,c in body["contexts"].items():
        scores={w:{t:paired.assess(r,c["caps"],split.SPACER) for t,r in schedules.items()} for w,schedules in runs.items()}
        best=decide(scores,body["masses_kg"])
        choice=c["choice"]
        status=scores[choice["wall"]][str(choice["ticks"])]["status"] if choice else "abstained"
        comparable=status=="feasible" and best is not None
        outcomes[name]=dict(choice=choice,status=status,retrospective_oracle=best,
                            missed_feasible_choice=choice is None and best is not None,
                            route_time_regret_s=2*(choice["ticks"]-best["ticks"])/32 if comparable else None,
                            mass_difference_kg=body["masses_kg"][choice["wall"]]-body["masses_kg"][best["wall"]] if comparable else None,
                            scores=scores)
    return dict(schedule_sha256=SCHEDULE_SHA,control_sha256=paired.PINS["spacer-grid-protocol"],outcomes=outcomes,
                coverage="One ordered spacer pair with actual two-mark handoff; 55 unexecuted pairs have unknown timing outcomes")


def audit():
    seal=freeze()
    return dict(schema="daedalus.spacer_sealed_schedule.v1",development=seal,evaluation=score(seal))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
