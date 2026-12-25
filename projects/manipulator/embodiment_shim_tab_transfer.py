"""Two predeclared, independent synthetic tab inspections for the frozen axis policy."""
import json
from core.assembly import forward_kinematics
from . import embodiment_axial_registration_probe as prior

axis, rail, source = prior.axis, prior.rail, prior.source
SHA = "134eb8403ca0973acabdd046f3f9ad65655715b6c9d7bc543140a9008dd15bab"
SITES = {"tab_a":[.4384,.1877,.0283],"tab_b":[.4626,.1712,.0124]}
ARCHIVE = prior.ARCHIVE.with_name("embodiment-shim-tab-transfer-v1.json")


def audit():
    pin = source.radial.previous.pinned
    last = pin(prior.ARCHIVE,SHA)
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in last["sources"].items()}
    bank = axis.edge.exclusions([last,*docs.values()])
    sealed = docs[axis.ARCHIVE.name]
    model = sealed["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    radial = docs[source.radial.ARCHIVE.name]["model"]
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    pair = docs[prior.prior.wall.ARCHIVE.name]
    choice = docs[prior.prior.ARCHIVE.name]
    if (source.digest(model)!=sealed["model_sha256"] or source.digest(octant)!=model["source_octant_sha256"]
            or source.digest(radial)!=earlier["base_sha256"] or pair["limits"]!=sealed["limits"]):
        raise ValueError("Inconsistent model or task protocol")
    driver = prior.prior.wall.PART
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    releases = {"3.5":docs[rail.ARCHIVE.name]["cases"][driver]["legs"][0]["start"],"4.0":pair["candidate"]["released_state"]}
    cases,episodes = {},{}
    for gauge,own in releases.items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(gauge)))
        props = source.transfer.wall.properties(arm)
        if props!=pair["properties"][gauge] or source.digest(own)!=choice["cases"][gauge]["release_sha256"]:
            raise ValueError("Different commissioned release or arm")
        measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        cases[gauge] = {}
        for protocol,state in (("own_commissioned",own),("matched_3.5mm_release",releases["3.5"])):
            ids = []
            for name,goal in SITES.items():
                eid = source.digest([props["design_sha256"],sealed["model_sha256"],state,goal])
                ids.append(eid)
                if eid in episodes:
                    continue
                tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                axis.edge.reject_overlap(goal,tool,bank)
                base = axis.learned.adapter.infer(radial,earlier,tool,goal)
                old = axis.learned.infer(base,octant,tool,goal)
                decision = axis.learned.infer(old,model,tool,goal)
                if decision is not old and decision["command_m"] is not None:
                    decision = dict(decision,branch="axis_augmented_linear")
                result = rail.edge.execute(arm,state,goal,decision,measure,pair["rotor_inertia_kg_m2"],pair["limits"])
                run = result["run"]
                if run and (source.digest(run["trace"])!=run["trace_sha256"] or any(run["trace"][0][k]!=state[k] for k in rail.STATE)):
                    raise ValueError("Inconsistent dynamic replay")
                episodes[eid] = dict(result,site=name,request=dict(tool_xyz=tool,goal_xyz=goal),ik_seed_rad=state["q_rad"],
                                     start=state,design_sha256=props["design_sha256"])
            n = sum(episodes[e]["status"]=="passed" for e in ids)
            cases[gauge][protocol] = dict(episodes=ids,passes=n,required=len(SITES),all_sites_pass=n==len(SITES),
                                         start_sha256=source.digest(state),forearm_mass_kg=props["beam"]["mass_kg"])
    return dict(schema="daedalus.shim_tab_transfer.v1",family="two_shim_tab_centers",split="predeclared_authored_evaluation",
                goals_world_m=SITES,task_sha256=source.digest(SITES),sites_independent=True,seed_source="archived commissioning releases",
                policy_sha256=sealed["model_sha256"],frozen_base_sha256=model["source_octant_sha256"],trained_on_this_task=False,
                parent_sha256=SHA,sources=last["sources"],overlap_bank_sha256=source.digest(bank),limits=pair["limits"],
                controller_hz=32,plant_hz=256,deadline_per_site_s=.5,drive=driver,payload_kg=pair["payload_kg"],
                cases=cases,episodes=episodes,physical_measurements=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
