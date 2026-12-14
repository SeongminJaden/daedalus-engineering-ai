"""Recheck paired bore fit and static workpiece reserve after a common plate shift."""
import json
from pathlib import Path

import numpy as np

from projects.manipulator.drive_mount_gravity import drive_mount_gravity, read_bom


def study(data):
    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    stock = read("fastener-fit")["block"]
    centers = np.array([h["center_yz_m"] for h in stock["through_holes_x"]])
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059])
    poses = read("mount-poses")
    rows = []
    for name in ("flex","plus"):
        bom = read_bom(data/f"offset-grip-{name}-bom.csv")
        masses = read(name+"-masses")
        for pattern,travel in (("common",.05),("common",.15),("common",.30),("opposed",.30)):
            bias = np.tile([-.00025,-.00015],(4,1))
            if pattern=="opposed":
                bias[2:] *= -1
            spec = dict(shank_diameter_m=.0025,plate_min_diameter_m=.00295,
                        flange_min_diameter_m=.00295,flange_centers_yz_m=centers.tolist(),
                        plate_position_tolerance_yz_m=[.0001]*2,flange_position_tolerance_yz_m=[.0001]*2)
            bounds = [[sign*travel/1000]*2 for sign in (-1,1)]

            def evaluate(shift,fit):
                holes = [dict(center_yz_m=p,diameter_m=.003) for p in (centers+bias+shift).tolist()]
                center = np.array(stock["center_m"])
                center[1:] += shift
                block = dict(stock,center_m=center.tolist(),through_holes_x=holes)
                return drive_mount_gravity(bom,masses,poses,static_loads=dict(load,fixture_block=block),
                        fastener_fit=fit,size_static_payload=True,payload_com_tolerance_m=[.0004]*3)["static_holding"]

            initial = evaluate(np.zeros(2),dict(spec,plate_translation_bounds_yz_m=bounds))
            fit = initial["fastener_fit"]
            solution = fit["common_plate_translation"]
            shift = np.array(solution["plate_shift_yz_m"])
            shifted = evaluate(shift,spec)
            replay = shifted["fastener_fit"]
            gaps = [r["worst_case"]["offset_margin_m"] for r in replay["holes"]]
            np.testing.assert_allclose(min(gaps),solution["minimum_offset_margin_m"],atol=1e-12,rtol=0)
            if replay["passes"] != solution["passes"]:
                raise ValueError("Translation did not replay")
            limit = shifted["payload_capacity"]["placement_tolerance"]["continuous_proxy"]["maximum_payload_kg"]
            rows.append(dict(bom=name,pattern=pattern,travel_mm=travel,initial_passes=fit["passes"],
                             shift_mm=(1000*shift).tolist(),margin_mm=1000*min(gaps),
                             shifted_passes=replay["passes"],reserve_g=1000*(limit-load["payload_kg"])))
    return rows


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
