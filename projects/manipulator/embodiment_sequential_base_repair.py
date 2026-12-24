"""Check the registered rectangular base resize on frozen sequential-policy configurations."""
import json
import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.inertia import link_inertia
from . import embodiment_demo_handoff_replay_contract as contract
from . import embodiment_sequential_matched_stock as baseline

STOCK_SHA = "d440b567e500709c141842cd7fa2c51e456a214012b89c4db90c92836357bd09"
STOCK_PATH = baseline.BUDGET_PATH.with_name("embodiment-sequential-matched-stock-v1.json")


def study():
    old = baseline.choice.paired.bundle.pinned(STOCK_PATH, STOCK_SHA)
    grid = contract.grid.repair.source.choice.prior.load(*contract.SOURCE)
    registered = {c["height_mm"]:c for c in grid["cases"] if c["width_mm"] == 90}
    density = grid["density_kg_m3"]
    kernel = baseline.stock.geometry.cad.require_kernel()
    designs, poses = [], {}
    for name, delta in (("short", -.02), ("nominal", 0.)):
        arm = baseline.stock._changed_forearm_length(baseline.stock.build_arm(),delta)
        changed = arm.model_copy(deep=True)
        newbase = changed.link("base_column")
        newbase.genome.section.outer_height_m = registered[150]["height_mm"]/1000
        pair = []
        for a, height in ((arm,90),(changed,150)):
            base = a.link("base_column")
            ds = baseline.digest(a.model_dump(mode="json"))
            section = base.genome.section
            if (section.outer_height_m*1000 != height or section.outer_width_m*1000 != 90
                or section.wall_thickness_m*1000 != registered[height]["wall_mm"]
                or base.mass_kg(density) != registered[height]["mass_kg"]
                or name=="short" and ds!=registered[height]["design_sha256"]):
                raise ValueError("Different registered base section")
            pair.append(dict(design_sha256=ds, height_mm=height, mass_kg=base.mass_kg(density),
                             local_com_inertia_kg_m2=link_inertia(base,density).tolist()))
        designs.append(dict(name=name,variants=pair))
        for key in sorted({o["state_id"] for o in old["occurrences"] if o["design"]==name and o["state_id"]}):
            state = old["states"][key]
            q = state["q_rad"]
            if key != baseline.digest([pair[0]["design_sha256"],q]):
                raise ValueError("Wrong original state")
            fk = forward_kinematics(arm,q).link_transforms
            new_fk = forward_kinematics(changed,q).link_transforms
            if any(not np.array_equal(f,new_fk[n]) for n,f in fk.items()):
                raise ValueError("Link transform changed")
            pairs = baseline.stock.geometry.contacts(changed,q,kernel)
            invariant = lambda rows:[p for p in rows if "base_column" not in p["pair"]]
            if invariant(pairs)!=invariant(state["pairs"]):
                raise ValueError("Geometry changed for a pair excluding the base")
            poses[key] = dict(q_rad=q, source_pairs_sha256=baseline.digest(state["pairs"]),
                              changed_state_id=baseline.digest([pair[1]["design_sha256"],q]),pairs=pairs)
    return dict(schema="daedalus.sequential_base_repair.v1", baseline_sha256=STOCK_SHA,
                section_grid_sha256=contract.SOURCE[1], density_kg_m3=density, designs=designs,
                occurrences=old["occurrences"], poses=poses, repaired_design_dynamics_assessed=False)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
