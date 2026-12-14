"""Check nominal washer support and reimport a mixed-density STEP assembly."""
import json
from pathlib import Path

import numpy as np

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom
from scripts.check_plate_heads import plate_solid


def export_stack(block,expected,path,*,pocket_mm=None):
    import build123d as cad

    if path.exists():
        raise FileExistsError(path)
    parts = [plate_solid(block)]
    spec = expected["washers_x"]
    height = spec["thickness_m"]*1000
    ring = cad.Cylinder(spec["outer_diameter_m"]*500,height,rotation=(0,90,0))
    ring -= cad.Cylinder(spec["inner_diameter_m"]*500,height+2,rotation=(0,90,0))
    for hole in spec["holes"]:
        position = np.array(hole["center_m"])*1000
        if pocket_mm:
            diameter,depth = pocket_mm
            face = position[0]-height/2
            cutter = cad.Cylinder(diameter/2,depth+1,rotation=(0,90,0))
            parts[0] -= cad.Pos(face+(1-depth)/2,*position[1:])*cutter
            position[0] -= depth
        parts.append(cad.Pos(*position)*ring)
    cad.export_step(cad.Compound(children=parts),str(path))
    solids = sorted(cad.import_step(str(path)).solids(),key=lambda s:s.volume,reverse=True)
    if len(solids)!=len(parts):
        raise ValueError("Expected separate plate and washer solids")
    densities = [block["density_kg_m3"]]+[spec["density_kg_m3"]]*spec["count"]
    masses = np.array([s.volume*d*1e-9 for s,d in zip(solids,densities)])
    centers = [tuple(s.center(cad.CenterOf.MASS)) for s in solids]
    np.testing.assert_allclose(masses.sum(),expected["mass_kg"],rtol=1e-9,atol=0)
    np.testing.assert_allclose(np.average(centers,axis=0,weights=masses)/1000,
                               expected["com_m"],atol=1e-10,rtol=0)


def study(data,step=None):
    from build123d import Circle, Pos, Rectangle

    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    block = read("fastener-fit")["block"]
    center = np.array(block["center_m"])
    center[1:] -= read("corrected-rotation")["plate_bias_m"]
    stock = dict(block,center_m=center.tolist(),dimensions_m=[.0102,.101,.036])
    plate = Pos(*(center[1:]*1000))*Rectangle(101,36)
    for hole in block["through_holes_x"]:
        plate -= Pos(*(1000*np.array(hole["center_yz_m"])))*Circle(hole["diameter_m"]*500)
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059])
    poses,masses = read("mount-poses"),read("flex-masses")
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    results = []
    for diameter in (6.,8.,9.5,10.):
        washers = dict(outer_diameter_m=diameter/1000,inner_diameter_m=.0032,
                       thickness_m=.0008,density_kg_m3=7850.,face="+x")
        assembly = dict(stock,washers_x=washers)
        r = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,fixture_block=assembly),
                                size_static_payload=True,payload_com_tolerance_m=[.0004]*3)["static_holding"]
        design = r["fixture_block"]
        w = design["washers_x"]
        ring = Circle(diameter/2)-Circle(1.6)
        areas = [(plate & (Pos(*(1000*np.array(h["center_m"][1:])))*ring)).area for h in w["holes"]]
        if (min(areas)>=ring.area-1e-8)!=w["seating_passes"]:
            raise ValueError("Nominal seating differs from CAD")
        if step is not None and diameter==8.:
            export_stack(assembly,design,step)
        q = r["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
        results.append(dict(outer_mm=diameter,washer_mass_g=w["total_mass_kg"]*1000,
                            minimum_supported_area_mm2=min(areas),annulus_mm2=ring.area,
                            edge_mm=w["minimum_edge_margin_m"]*1000,pair_mm=w["minimum_neighbor_margin_m"]*1000,
                            assembly_mass_g=design["mass_kg"]*1000,com_m=design["com_m"],
                            reserve_g=1000*(q["maximum_payload_kg"]-load["payload_kg"])))
    return results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=Path,help="Write and verify the nominal 8 mm washer assembly")
    print(json.dumps(study(Path("docs/physical_ai"),parser.parse_args().step),indent=2,allow_nan=False))
