"""Conditional design transfer of the sealed light-guide entry to a 3.6 mm forearm."""
import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_light_guide_entry_replay as baseline

SOURCE=("embodiment-light-guide-entry-replay-v1.json",
        "c97a4d80ce46badea5d581bba24c47dd50e3cabd29e4b12da91066f4120dd51c")
SECTIONS=((40,80,3.5),(40,80,3.6))


def summary(run,result,mass):
    return dict(mass_kg=mass,peak_requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],
                min_gap_mm=run["min_gap_mm"],displacement_m=run["displacement_m"],clipped=run["clipped_commands"],
                error_m=run["terminal_error_m"],checks=run["checks"],budget_margins=result["budget_margins"],
                status=result["status"],trace_sha256=run["trace_sha256"])


def audit():
    from . import embodiment_bayonet_socket_transfer as sim
    io=baseline.adapter.io
    parent=io.pinned(SOURCE)
    sealed=io.pinned(baseline.ADAPTER)
    if (parent["sources"].get(baseline.ADAPTER[0])!=baseline.ADAPTER[1] or parent["model_sha256"]!=sealed["model"]["sha256"]
        or parent["decision"]!=sealed["adapted"] or parent["goal_m"]!=sealed["goal_m"]
        or parent["fixture_seal"]!=sealed["fixture_seal"] or parent["rates_hz"]!=[32,256]
        or parent["payload_kg"]!=sim.rail.edge.prior.transfer.loaded.MASS):
        raise ValueError("Different frozen command, goal or physical protocol")
    old=parent["identity"]
    start=parent["start"]
    if io.digest(start)!=old["start_sha256"]:
        raise ValueError("Invalid donor release")
    bc=sim.source.radial.bc
    model=sim.source.transfer.wall
    donor=bc._changed_forearm_length(bc.build_arm(),-.02)
    a,b=[model.section_arm(donor,d) for d in SECTIONS]
    old_props,new_props=[model.properties(arm) for arm in (a,b)]
    if (old_props["design_sha256"]!=old["arm_sha256"] or new_props["design_sha256"]==old["arm_sha256"]
        or not np.array_equal(forward_kinematics(a,start["q_rad"]).tool,forward_kinematics(b,start["q_rad"]).tool)):
        raise ValueError("Geometry or release FK mismatch")
    mass=old["mass_kg"]+new_props["beam"]["mass_kg"]-old_props["beam"]["mass_kg"]
    identity=dict(arm_sha256=new_props["design_sha256"],mass_kg=mass,inertia_kg_m2=old["inertia_kg_m2"],
                  drive=old["drive"],donor_start_sha256=old["start_sha256"],own_commissioning=None)
    seal=io.digest([SOURCE,SECTIONS,identity,parent["decision"],parent["caps"],parent["limits"]])
    measure=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(b)
    entry=sim.rail.edge.execute(b,start,parent["goal_m"],parent["decision"],measure,old["inertia_kg_m2"],parent["limits"])
    if entry["ik"]["retarget_q_rad"]!=parent["entry"]["ik"]["retarget_q_rad"]:
        raise ValueError("Different kinematic reference")
    result=baseline.disposition(entry["run"],start,identity,parent["caps"])
    control=baseline.disposition(parent["entry"]["run"],start,old,parent["caps"])
    if control!=parent["result"]:
        raise ValueError("Donor budget parity changed")
    return dict(schema="daedalus.light_guide_midgauge_entry.v1",sources=dict([SOURCE,baseline.ADAPTER]),
                pre_replay_seal=seal,fixture_seal=parent["fixture_seal"],adapter_sha256=parent["model_sha256"],
                command=parent["decision"],start=start,caps=parent["caps"],limits=parent["limits"],payload_kg=parent["payload_kg"],
                rates_hz=parent["rates_hz"],deadline_s=parent["deadline_s"],donor_properties=old_props,candidate_properties=new_props,
                identity=identity,donor=summary(parent["entry"]["run"],control,old["mass_kg"]),
                candidate=summary(entry["run"],result,mass) if entry["run"] else None,entry=entry,result=result,
                witness=dict(status="conditional_handoff_available" if result["handoff"] else "blocked_by_entry",
                             decision=None,physical=None),
                scope="Single synthetic matched-start replay. Candidate plant/controller mass, inertia, beam and stock rebuilt. "
                      "Release state transferred from 3.5 mm donor; separate 3.6 mm commissioning, optics and witness motion unassessed.")


if __name__=="__main__":
    print(baseline.adapter.io.io.prior.encoded(audit()),end="")
