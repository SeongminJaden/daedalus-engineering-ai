"""Verify whether a center-wall micrometer replay can start from an achieved high datum."""
import json
from . import embodiment_stratified_episode_export as fmt

PAIR=("embodiment-micrometer-wall-pair-v1.json","e8846b791a5a477db73dfeba8fe635e7ac18b58064a8874e554920f9b274e9c0")
RESET=("embodiment-independent-reset-pair-v1.json","f6c1f915fb7add178ed569c113a840ce17c10c004f16b7777969528138134406")
ENTRY=("embodiment-lattice-datum-execution-v1.json","5c1331c25f7676509920c20d939567c396b50f4bc3185349330e19c7fd9ff051")
HIGH=("embodiment-route-equivariant-adapter-v1.json","7af55cbe24aa1ec3b8a37244bc789c4f0702c7d29e21a1bc22ecf03841d126bc")
STRIP=("embodiment-micrometer-strip-transfer-v1.json","1f9b8f59fd0fd283f8ba80b18273437631f9737c675c9b92a4347245ef7031f8")
FIELDS=("q_rad","qd_rad_s","reference_q_rad")


def achieved(w,start,goal):
    run=w["run"]
    if not run or w["assessment"]["passed"] is not True:
        return None
    trace=run["trace"]
    if (w["start"]!=start or w["assessment"]["goal_m"]!=goal or run["ticks"]!=64 or
            trace[-1]["tick"]!=64 or run["stop"] is not None or not all(run["checks"].values()) or
            fmt.digest(trace)!=w["assessment"]["trace_sha256"] or run["trace_sha256"]!=fmt.digest(trace)
            or fmt.digest({k:trace[0][k] for k in FIELDS})!=start["release_sha256"]):
        raise ValueError("Invalid prefix state or trace")
    return dict(identity=start["identity"],release_sha256=fmt.digest({k:trace[-1][k] for k in FIELDS}))


def inspect(ident,entry,high,start=None):
    first=[r for r in entry["rows"] if r["start"]["identity"]==ident]
    second=[r for r in high["route"] if r["start"]["identity"]==ident]
    result=dict(identity=ident,lattice_records=len(first),high_records=len(second),release=None,traces=[])
    if not first:
        return dict(result,status="missing_lattice_predecessor")
    r,=first
    if start is not None and r["start"]!=start:
        raise ValueError("Wrong commissioned release")
    key=r["policies"]["combined"]["execution"]
    if not key:
        return dict(result,status="lattice_not_executed")
    w=r["executions"][key]
    mid=achieved(w,r["start"],entry["registration"]["body"]["selected_goal_m"])
    if mid is None:
        return dict(result,status="lattice_gate_failed")
    result["traces"].append(w["run"]["trace_sha256"])
    if not second:
        return dict(result,status="missing_high_predecessor")
    r,=second
    if r["start"]!=mid or r["predecessor_trace_sha256"]!=result["traces"][0]:
        raise ValueError("Disconnected high predecessor")
    last=achieved(r["adapted"],mid,high["protocol"]["route_goal_m"])
    if last is None:
        return dict(result,status="high_gate_failed")
    result["traces"].append(r["adapted"]["run"]["trace_sha256"])
    return dict(result,status="verified_high_handoff",release=last)


def report(root=fmt.ROOT):
    refs=(PAIR,RESET,ENTRY,HIGH,STRIP)
    pair,reset,entry,high,strip=(fmt.read(root,*r) for r in refs)
    p=strip["protocol"]
    if (fmt.digest(p)!=strip["protocol_sha256"] or fmt.digest(reset["protocol"])!=reset["protocol_sha256"] or
            pair["model"]!=high["model"]["sha256"] or p["models"][1]!=pair["model"]
            or pair["goal_m"]!=p["selected_goal_m"] or pair["ticks"]!=[64,64,72]
            or p["payload_kg"]!=pair["payload_kg"] or p["payload_kg"]!=reset["protocol"]["load_kg"]):
        raise ValueError("Incompatible task, load or model")
    center,=(r for r in reset["rows"] if r["wall_mm"]==3.6)
    start=dict(identity=center["identity"],release_sha256=fmt.digest(center["release"]))
    hold=center["phases"]["hold"]
    if (start["release_sha256"]!=center["release_sha256"] or hold["failures"] or center["phases"]["movement"]["failures"] or
            {k:hold["run"]["trace"][-1][k] for k in FIELDS}!=center["release"]):
        raise ValueError("Unverified center commissioning")
    controls={}
    for wall,old in pair["samples"].items():
        evidence=inspect(old["identity"],entry,high)
        if evidence["release"]!=old["start"] or evidence["traces"]!=old["prefix_traces"]:
            raise ValueError("Endpoint control mismatch")
        controls[wall]=dict(prefix=evidence,route=old)
    center_prefix=inspect(center["identity"],entry,high,start)
    if center_prefix["status"]!="missing_lattice_predecessor" or center_prefix["high_records"]:
        raise ValueError("Registered prefix availability changed")
    return dict(schema="daedalus.micrometer_center_entry.v1",sources=dict(refs),goal_m=pair["goal_m"],model=pair["model"],
                ticks=pair["ticks"],payload_kg=pair["payload_kg"],center_commissioned_start=start,
                center_prefix=center_prefix,center_suffix=dict(status="blocked_predecessor",action=None,run=None,physical_passed=None),
                endpoint_controls=controls,discrete_decisions=pair["decisions"],minimum_new_rollouts_for_passing_center=3,
                scope="Authenticated route archives contain neither center prefix leg. Lower and upper endpoint controls "
                "are matched to their own verified handoffs. A three-rollout minimum assumes that every preceding gate passes. "
                "No center policy query, simulation, interval certificate or hardware result.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
