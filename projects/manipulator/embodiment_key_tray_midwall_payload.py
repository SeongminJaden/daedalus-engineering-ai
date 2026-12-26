"""Commission one hypothetical 4.05 mm gauge and transfer the archived key-tray command."""
from . import embodiment_key_tray_payload_retime as prior

PARENT = ("embodiment-key-tray-payload-retime-v1.json",
          "5c0c69eed1525e0636a449e64e04c0dcb1e475b3a8626f75d25ca57e5b1b3c8f")
WALL_MM = 4.05


def common_command(cases):
    left,right = (cases[w] for w in ("4.0","4.1"))
    for row in (left,right):
        if row["action"]["status"]!="issued" or row["action"]["command_m"]!=row["goal_m"]:
            raise ValueError("Missing issued goal")
    if left["goal_m"]!=right["goal_m"] or left["policy_sha256"]!=right["policy_sha256"]:
        raise ValueError("Different policy or Cartesian command")
    return left["goal_m"]


def audit():
    from . import embodiment_key_tray_20tick as sim

    data = prior.data
    pin = data.dataset.pinned
    root = data.dataset.ROOT
    parent = pin(root/PARENT[0],PARENT[1])
    lineage = pin(root/prior.SOURCE[0],prior.SOURCE[1])
    if (parent["parent_sha256"]!=prior.SOURCE[1] or parent["payload_kg"]!=.225 or parent["revised_ticks"]!=32
            or parent["rates_hz"]!=[32,256] or parent["commissioning_payload_kg"]!=.2):
        raise ValueError("Changed timing or load")
    goal = common_command(parent["cases"])
    setup = pin(sim.payload_trial.ARCHIVE,lineage["rotor_source_sha256"])
    protocol = pin(root/"embodiment-arch-commissioning-dynamics-v1.json",lineage["protocol_sha256"])
    bc = sim.source.radial.bc
    shell = sim.source.transfer.wall
    blank = bc._changed_forearm_length(bc.build_arm(),-.02)
    arm = shell.section_arm(blank,(40,80,WALL_MM))
    props = shell.properties(arm)
    masses = []
    controls = {}
    for w,src in parent["cases"].items():
        file,sha = parent["controls"][w]
        record = pin(root/file,sha)
        spec = record["receipt"]["body"]
        ref_props = shell.properties(shell.section_arm(blank,(40,80,float(w))))
        if (ref_props["design_sha256"]!=src["design_sha256"] or spec["limits"]!=protocol["limits"]
                or spec["policy_sha256"]!=src["policy_sha256"] or record["legs"][0]["policy"]!=src["action"]):
            raise ValueError("Control lineage mismatch")
        masses.append(record["mass_kg"]+(props["beam"]["mass_kg"]-ref_props["beam"]["mass_kg"]))
        controls[w]=dict(design_sha256=src["design_sha256"],release_sha256=src["release_sha256"],
                         mark=src["retimed"],selection_caps=spec["selection_caps"],mass_limit_kg=spec["mass_limit_kg"])
    if (abs(masses[0]-masses[1])>1e-12 or controls["4.0"]["selection_caps"]!=controls["4.1"]["selection_caps"]
            or controls["4.0"]["mass_limit_kg"]!=controls["4.1"]["mass_limit_kg"]):
        raise ValueError("Incompatible mass or caps")
    caps = controls["4.0"]["selection_caps"]
    mass_ok = masses[0]<=controls["4.0"]["mass_limit_kg"]
    measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    inertia = setup["rotor_inertia_kg_m2"]
    target = protocol["cases"]["short"]
    state = setup["folded_start"]
    phases = {}
    for name,ticks,gates in [("movement",64,sim.design.prior.MOTION),("hold",16,sim.design.prior.HOLD)]:
        if state is None:
            phases[name]=None
            continue
        run = sim.payload_trial.movement(arm,arm,measure,state,target["target_q_rad"],target["target_tcp_m"],
                                        ticks,inertia,protocol,mass=.2)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=setup["outcomes"]["4.0"][name]["source_reference_sha256"]:
            raise ValueError("Changed commissioning reference")
        row,state=sim.design.prior.phase(run,state,ticks,gates)
        summary=prior.step.summarize(run,gates,caps)
        phases[name]=dict(phase=row,metrics=summary)
        if not summary["passed"]:
            state=None
    release = state
    ik = mark = None
    status = "blocked_commissioning"
    if release is not None:
        ik = bc.solve_position(arm,goal,release["q_rad"],.0001,[4.]*6,70,2700.)
        status = "blocked_ik"
        if ik["within_joint_limits"] and ik["position_status"]=="reached":
            run = sim.payload_trial.movement(arm,arm,measure,release,ik["retarget_q_rad"],goal,32,inertia,protocol,mass=.225)
            if any(run["trace"][0][k]!=release[k] for k in ("q_rad","qd_rad_s","reference_q_rad")):
                raise ValueError("Lost achieved handoff")
            summary=prior.step.summarize(run,sim.design.prior.MARK,caps)
            mark=dict(metrics=summary,trace=run["trace"],reference_sha256=run["source_reference_sha256"])
            status="passed" if summary["passed"] and mass_ok else "failed"
    return dict(schema="daedalus.key_tray_midwall_payload.v1",parent_sha256=PARENT[1],source_sha256=prior.SOURCE[1],
                commissioning_source_sha256=lineage["rotor_source_sha256"],protocol_sha256=lineage["protocol_sha256"],
                controls=controls,geometry=props,mass_kg=masses[0],mass_pass=mass_ok,policy_sha256=parent["cases"]["4.0"]["policy_sha256"],
                command_m=goal,phases=phases,release=release,release_sha256=data.digest(release) if release else None,
                ik=ik,mark=mark,status=status,payloads_kg=[.2,.225],rates_hz=[32,256],ticks=[64,16,32],
                scope="Hypothetical 4.05 mm section; 200 g independent commissioning then 225 g known-load mark. "
                      "Archived command replay; new-release policy query, full route and manufacturability unassessed.")


if __name__=="__main__":
    print(prior.data.dataset.prior.encoded(audit()),end="")
