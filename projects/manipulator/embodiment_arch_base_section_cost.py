"""Section mass and bending rigidity at the first tested positive-gap base height."""
import hashlib
import json

from core.materials import DEFAULT_DB_PATH, get_material
from . import embodiment_arch_route_stock as stock

HEIGHT = ("embodiment-arch-route-stock-height-v1.json",
          "fb86b3abd277fb7d023f28722fe413ef4e6e5c9b438acd6911de94c1ae90391c")


def properties(link, material):
    p = link.genome.section_properties()
    return dict(area_m2=p.area_m2, mass_per_m_kg_m=material.density_kg_m3*p.area_m2,
                blank_mass_kg=link.mass_kg(material.density_kg_m3),
                i_about_link_z_m4=p.i_x_m4, i_about_link_y_m4=p.i_y_m4,
                ei_about_link_z_nm2=material.youngs_modulus_pa*p.i_x_m4,
                ei_about_link_y_nm2=material.youngs_modulus_pa*p.i_y_m4)


def study():
    fixed = stock.local.base.fixed
    history = fixed.load(*HEIGHT)
    route = fixed.load(*stock.SOURCE)
    passing = min((t for t in history["trials"] if t["all_sampled_clear"]),key=lambda t:t["height_mm"])
    baseline, = (t for t in history["trials"] if t["height_mm"] == 90)
    results = []
    for trial in (baseline, passing):
        if len(trial["poses"]) != 84 or trial["all_sampled_clear"] != all(
                s["status"] == "positive_gap" for s in trial["poses"].values()):
            raise ValueError("Archived stock verdict differs")
        ids = set()
        common = None
        for row in route["rows"]:
            parent = row["design_sha256"]
            if parent in ids:
                continue
            ids.add(parent)
            arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), row["forearm_change_m"])
            arm.tool_offset_m += route["extension_local_x_m"]
            if fixed.bc._digest(arm.model_dump(mode="json")) != parent:
                raise ValueError("Original arm differs")
            link = arm.link("base_column")
            link.genome.section.outer_height_m = trial["height_mm"]/1000
            if fixed.bc._digest(arm.model_dump(mode="json")) != trial["design_sha256_by_parent"][parent]:
                raise ValueError("Section change differs from CAD candidate")
            material = get_material(link.genome.material_id)
            current = dict(section_m=link.genome.section.model_dump(mode="json"), length_m=link.length_m,
                           material_id=link.genome.material_id, density_kg_m3=material.density_kg_m3,
                           youngs_modulus_pa=material.youngs_modulus_pa, properties=properties(link, material))
            if common is not None and common != current:
                raise ValueError("Column sections differ across forearm variants")
            common = current
        results.append(dict(height_mm=trial["height_mm"], mapped_designs=trial["design_sha256_by_parent"], **common))
    original, candidate = [r["properties"] for r in results]
    return dict(schema="daedalus.arch_base_section_cost.v1", sources=dict([HEIGHT,stock.SOURCE]),
                material_file_sha256=hashlib.sha256(DEFAULT_DB_PATH.read_bytes()).hexdigest(),
                cases=results, change={k:candidate[k]-v for k,v in original.items()},
                ratio={k:candidate[k]/v for k,v in original.items()},
                scope="Prismatic hollow stock using the genome material entry. Link X is longitudinal; "
                      "Y is section height and Z is width. EI is linear section bending rigidity; "
                      "no end interfaces, applied loads, strength, actuator sizing or assembly qualification.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
