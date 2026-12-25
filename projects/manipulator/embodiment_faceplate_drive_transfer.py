"""Frozen policy and two commissioned shoulder drives on two authored faceplate marks."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_rail_sequence as rail
from . import embodiment_axial_registration_probe as probe

axis, source = probe.axis, rail.source
ARCHIVE = rail.ARCHIVE.with_name("embodiment-faceplate-drive-transfer-v1.json")
GOALS = ([.448,.180,.025],[.456,.186,.027])
RECENT = {
    "embodiment-axial-registration-probe-v1.json": "134eb8403ca0973acabdd046f3f9ad65655715b6c9d7bc543140a9008dd15bab",
    "embodiment-off-axis-handoff-v1.json": "a3ed8225c585c0e762f74d6e94113a5310a5db9ae43038f34424e2448640b01b",
    "embodiment-handoff-composition-v1.json": "5154fb5788e8262060e983145c620c0991391db42706fa61a0d39f5b7393fe04",
    "embodiment-latch-gain-transfer-v1.json": "89474bf16b849ad25c6b8422d4eba15ff1b2767e1e365b4baf570269d0278656",
    "embodiment-clip-gain-transfer-v1.json": "51466539cb3d2ccdf116c515fd7631cb7ffb93c4efe2ad16d76d07d68727e66b",
    "embodiment-bracket-wall-choice-v1.json": "3d06884f7217f3f4e477752807fcd36b8a82e1d33e05c7f05b9e79304bad465c",
    "embodiment-ring-codesign-v1.json": "2a824e3964e7e11c8591a46c5671260ecd472f5667564cde1d793d154078f380",
    "embodiment-rivet-loaded-commission-v1.json": "bcf0c8f6252d7bb415bfefca7333e676997febe7b5e7c3501c6cd9daab2813c2",
    "embodiment-shim-tab-order-v1.json": "f2622055183488016827bbfb1843fcf24334fd093ed655c93a611a60c760c8da",
    "embodiment-shim-tab-transfer-v1.json": "35b7413e38ac67608c2e849d5e381189dac9c73e7defe007a82791251829be43",
}


def audit():
    pin = source.radial.previous.pinned
    pins = dict(probe.PINS, **RECENT)
    sealed = pin(axis.ARCHIVE, pins[axis.ARCHIVE.name])
    for name, sha in sealed["source_hashes"].items():
        if pins.setdefault(name, sha) != sha:
            raise ValueError("Inconsistent source hashes")
    docs = {name:pin(ARCHIVE.with_name(name), sha) for name, sha in pins.items()}
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    model = sealed["model"]
    drive_choice = docs["embodiment-lateral-commissioned-drive-choice-v1.json"]
    if (source.digest(model)!=sealed["model_sha256"] or source.digest(octant)!=model["source_octant_sha256"]
            or source.digest(earlier)!=docs[axis.learned.ARCHIVE.name]["old_policy_sha256"]
            or source.digest(radial)!=earlier["base_sha256"] or drive_choice["mass_cap_kg"]!=1.30):
        raise ValueError("Frozen policy or mass cap changed")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    arm_sha = source.transfer.wall.properties(arm)["design_sha256"]
    if arm_sha!=sealed["design_sha256"] or arm_sha!=drive_choice["design_sha256"]:
        raise ValueError("Different arm")
    known = [{"goal_m":g} for d in docs.values() for g in d.get("goals",[])
             if axis.edge.coordinates(g)]
    bank = axis.edge.exclusions([*docs.values(),known])
    for goal in GOALS:
        if any(np.allclose(g, goal,rtol=0,atol=1e-12) for g in bank[0]):
            raise ValueError("Repeated goal")
    releases = docs[rail.ARCHIVE.name]
    specs = rail.edge.prior.transfer.prior.sizing.references()
    measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    limits = sealed["limits"]
    cases = {}
    for part, row in drive_choice["rows"].items():
        episode = (drive_choice["candidate"] if part == rail.edge.panel.choice.AK10
                   else docs[rail.edge.panel.choice.PARENT])
        start = rail.edge.prior.release_state(episode,row["phase_trace_sha256"])
        if (source.digest(start)!=sealed["cases"][part]["start_sha256"] or
                start!=releases["cases"][part]["legs"][0]["start"]):
            raise ValueError("Wrong drive-specific release")
        inertia = specs[part]["ideal_output_rotor_inertia_kg_m2"]
        def step(state,goal):
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            axis.edge.reject_overlap(goal,tool,bank)
            original = axis.learned.adapter.infer(radial,earlier,tool,goal)
            octant_decision = axis.learned.infer(original,octant,tool,goal)
            decision = axis.learned.infer(octant_decision,model,tool,goal)
            if decision is not octant_decision and decision["command_m"] is not None:
                decision = dict(decision,branch="axis_augmented_linear")
            result = rail.edge.execute(arm,state,goal,decision,measure,inertia,limits)
            return dict(result,request=dict(tool_xyz=tool,goal_xyz=goal),
                        overlap_checked=True,policy_sha256=sealed["model_sha256"])
        legs = probe.ordered(start,GOALS,step)
        eligible = row["combined_mass_kg"]<=1.30 and all(r["status"]=="passed" for r in legs)
        cases[part] = dict(start_sha256=source.digest(start),commissioning_traces=row["phase_trace_sha256"][:2],
                           combined_mass_kg=row["combined_mass_kg"],rotor_inertia_kg_m2=inertia,
                           mass_within_cap=row["combined_mass_kg"]<=1.30,
                           observed_runs=sum(bool(r["outcome"] and r["outcome"]["run"]) for r in legs),
                           legs=legs,eligible=eligible)
    return dict(schema="daedalus.faceplate_drive_transfer.v1",family="ordered_stepped_faceplate_fiducials",
                split="authored_evaluation",frame=releases["frame"],goals_m=GOALS,task_sha256=source.digest(GOALS),
                release_protocol="Each archived 125 g commissioning hold; shared with prior drive studies",
                payload_kg=.125,deadlines_s=[.5,1.],control_hz=32,plant_hz=256,design_sha256=arm_sha,
                policy_sha256=sealed["model_sha256"],limits=limits,mass_cap_kg=1.30,sources=pins,
                overlap_bank_sha256=source.digest(bank),bank_sizes=[len(v) for v in bank],cases=cases,
                lightest_eligible=min((p for p,c in cases.items() if c["eligible"]),
                                      key=lambda p:(cases[p]["combined_mass_kg"],p),default=None))


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",",":"),allow_nan=False))
