"""Compare archived normal-stress demand with traceable published coupon yield references."""
import json
from core.materials.printed import PRINTED_MATERIALS
from . import embodiment_development_wall_replay as replay

SOURCE = ("embodiment-development-wall-replay-v1.json",
          "20a94b4fc335884f0a492c41c4acbe68dd0c1d9c6f74d007f5237f1f45020059")


def study():
    read = replay.screen.prior.geom.task.postures.prior.load
    evidence = read(*SOURCE)
    references = {}
    rows = []
    for case in evidence["cases"]:
        arm = replay.screen.section_arm(replay.model._changed_forearm_length(replay.model.build_arm(),case["forearm_change_m"]),
                                      (50,70,case["wall_mm"]))
        if replay.model._digest(arm.model_dump(mode="json")) != case["design_sha256"]:
            raise ValueError("Material lookup design mismatch")
        material = arm.link("forearm").genome.material_id
        ratios = {}
        assessed = [s for s in case["matched_structure"] if s["matched"] and s["wall_screen_row"]["effective"] is not None]
        peak = max(assessed,key=lambda s:s["wall_screen_row"]["effective"]["peak_stress_pa"])
        demand = peak["wall_screen_row"]["effective"]["peak_stress_pa"]
        for entry in PRINTED_MATERIALS.values():
            if entry.base_material_id != material:
                continue
            for direction,p in entry.directions.items():
                key = f"{entry.id}/{direction.value}"
                references[key] = dict(machine=entry.machine,document_title=entry.document_title,
                    document_url=entry.document_url,standard=entry.standard,reported_as=p.printed_as,
                    yield_pa=p.yield_strength_pa,recorded_on=entry.read_on)
                ratios[key] = p.yield_strength_pa/demand if p.yield_strength_pa is not None and demand>0 else None
        rows.append(dict(design_sha256=case["design_sha256"],material_id=material,
            wall_mm=case["wall_mm"],forearm_change_m=case["forearm_change_m"],assessed_interior_ticks=len(assessed),
            unassessed_ticks=[s["step"] for s in case["matched_structure"] if s not in assessed],
            governing_step=peak["step"],peak_absolute_root_normal_stress_pa=demand,
            coupon_yield_to_peak_normal_demand=ratios,design_allowable_pa=None,design_factor_of_safety=None))
    archive=dict(schema="daedalus.inspection_strength_basis.v1",source_sha256=SOURCE[1],references=references,rows=rows,
                 scope="Coupon tensile yields divided by sampled peak absolute normal stress are descriptive reference ratios. Candidate manufacturing machine, orientation, part-specific guaranteed allowable and compression/fatigue/buckling criteria are unregistered. No design safety factor or qualification. No external source re-verification.")
    return dict(archive,content_sha256=replay.model._digest(archive))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
