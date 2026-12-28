"""Paired six-second, common-release evaluation of two simulated annular sectors."""
import json
from . import embodiment_connector_loaded_commission
from . import embodiment_annular_opposite_repeat as repeat
from . import embodiment_annular_tare_selection as selection

w = repeat.w
outward = repeat.returning.outward
SOURCE = ("embodiment-annular-opposite-repeat-v1.json",
          "c29aa9b702466ec102763d82503d9c21c8b789afbd4babf0c859fb3f9ae3e8c9")
PHASES = ["first_index"]*4 + ["return"] + ["second_index"]*4


def audit(runs, start, expected_rms, terminal):
    if len(runs)!=9:
        raise ValueError("Expected nine observed movements")
    state = start
    records = []
    for i,(phase,run) in enumerate(zip(PHASES,runs,strict=True)):
        n = 64 if phase=="return" else 16
        w.arc.arms.loaded.enc.comparison.verify_trace(run,state)
        if repeat.commands(run)!=n or run["ticks"]!=n:
            raise ValueError("Command count mismatch")
        trace=run["trace"]
        ref=[dict(time_s=t["time_s"],reference_q_rad=t["reference_q_rad"]) for t in trace]
        if w.io.digest(ref)!=run["source_reference_sha256"] or any(t["time_s"]!=j/32 for j,t in enumerate(trace)):
            raise ValueError("Reference or clock mismatch")
        state=w.repeat.returning.accounting.state(trace[-1])
        records.append(dict(phase=phase,knot=None if i==4 else i%5+1,commands=n,
                            trace_sha256=run["trace_sha256"],reference_sha256=run["source_reference_sha256"],
                            start_reference_rad=trace[0]["reference_q_rad"],end_reference_rad=state["reference_q_rad"],
                            terminal_error_m=trace[-1]["error_m"],min_gap_mm=run["min_gap_mm"],
                            peak_requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],
                            clipped_commands=run["clipped_commands"]))
    rms=w.repeat.rms(runs)
    if (state!=terminal or rms!=expected_rms
            or [r["reference_sha256"] for r in records[:4]]!=[r["reference_sha256"] for r in records[5:]]):
        raise ValueError("Route terminal, applied motor duty or repeated references mismatch")
    return dict(movements=records,commands=sum(r["commands"] for r in records),six_second_rms_nm=rms,
                achieved_terminal_sha256=w.io.digest(state))


def report(root=w.io.ROOT):
    refs=(SOURCE,repeat.SOURCE,repeat.returning.SOURCE,outward.SOURCE,outward.first.CALIBRATION,
          outward.first.ik.SOURCE,outward.first.ik.transfer.data.fine.SOURCE, w.route.prior.previous.returning.ARC)
    second,ret,index,first,negative,reg,coarse,ring=[w.io.read(root,*ref) for ref in refs]
    plan=reg["registration"]
    if (any(second["sources"][n]!=h for n,h in (refs[1],refs[2],refs[3],refs[5]))
            or first["sources"][refs[4][0]]!=refs[4][1] or negative["sources"][refs[6][0]]!=refs[6][1]
            or negative["sources"][refs[7][0]]!=refs[7][1] or ring["plan"]["sweep_rad"]!=-plan["sweep_rad"]
            or w.io.digest(plan)!=second["registration_sha256"] or negative["factors"]!=second["build_factors"]
            or float(negative["estimate_nm"])!=second["sensor_estimate_nm"] or negative["build"]!="low_preload"
            or any(coarse[k]!=plan[k] for k in ("design","nominal_spring","payload_kg","limits","caps",
                                                 "arc_cap_m","shoulder_rms_cap_nm"))
            or negative["start_sha256"]!=w.io.digest(first["start"]) or negative["start_sha256"]!=plan["release_sha256"]):
        raise ValueError("Incompatible design, calibration, release or sources")
    if not negative["result"]["passed"] or second["status"]!="passed":
        raise ValueError("Six-second paired observations required")
    actual,positive_prefix=repeat.return_handoff(ret,index,first)
    if actual!=second["segments"][0]["start"]:
        raise ValueError("Second index start mismatch")
    pos=positive_prefix+[s["run"] for s in second["segments"]]
    if [r["trace_sha256"] for r in pos]!=second["trace_ids"]:
        raise ValueError("Unmatched opposite route traces")
    phases=negative["result"]["phases"]
    neg=[k["run"] for k in phases["first_index"]["segments"]]+[phases["return"]["run"]]+[
        k["run"] for k in phases["second_index"]["segments"]]
    neg_episode=audit(neg,first["start"],negative["result"]["six_second_rms_nm"],negative["result"]["terminal"])
    pos_episode=audit(pos,first["start"],second["six_second_rms_nm"],second["terminal"])
    neg_episode.update(passed=True, sweep_rad=ring["plan"]["sweep_rad"],
                       max_sampled_arc_m=max(phases[p]["observed_path"]["max_arc_distance_m"] for p in ("first_index","second_index")))
    pos_episode.update(passed=True, sweep_rad=plan["sweep_rad"],
                       max_sampled_arc_m=max(index["sampled_path"]["max_arc_distance_m"],
                                             max(s["sampled_path"]["max_arc_distance_m"] for s in second["segments"])))
    comparisons=[dict(phase=a["phase"],knot=a["knot"],same_reference=a["reference_sha256"]==b["reference_sha256"],
                      same_start_reference=a["start_reference_rad"]==b["start_reference_rad"],
                      same_end_reference=a["end_reference_rad"]==b["end_reference_rad"],
                      same_achieved_trace=a["trace_sha256"]==b["trace_sha256"])
                 for a,b in zip(neg_episode["movements"],pos_episode["movements"],strict=True)]
    panel = w.io.read(root, *selection.SOURCE)
    reused = "low_preload/0.002/0.304"
    if (panel["episodes"][reused]["trace_sha256"] != [r["trace_sha256"] for r in neg_episode["movements"]]
            or panel["start_sha256"] != negative["start_sha256"]):
        raise ValueError("Mismatched reused calibration episode")
    return dict(schema="daedalus.embodiment.annular-direction-pair.v1", sources=dict((*refs, selection.SOURCE)),
                evaluation_group=panel["evaluation_group"], split=panel["split"], reused_negative_episode=reused,
                design=plan["design"],start_sha256=negative["start_sha256"],payload_kg=plan["payload_kg"],
                sensor_step_nm=".002",sensor_estimate_nm=negative["estimate_nm"],build_factors=negative["factors"],
                nominal_spring=plan["nominal_spring"],caps=plan["caps"],limits=plan["limits"],
                arc_cap_m=plan["arc_cap_m"],shoulder_rms_cap_nm=plan["shoulder_rms_cap_nm"],
                directions=dict(negative=neg_episode,positive=pos_episode),aligned_movements=comparisons,
                scope="One matched build, reading, and release with two different Cartesian sectors. "
                      "Movements and repeated reference knots belong to the same evaluation group. "
                      "Other builds, readings and installed hardware remain unassessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
