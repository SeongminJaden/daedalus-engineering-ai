"""Nominal and displaced washer projections on a corrected plate."""
import json
from pathlib import Path

import numpy as np

from projects.manipulator.drive_mount_gravity import drive_mount_gravity, read_bom


def study(data):
    from build123d import Circle, Pos, Rectangle

    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    stock = read("fastener-fit")["block"]
    correction = read("corrected-rotation")
    center = np.array(stock["center_m"])
    center[1:] -= correction["plate_bias_m"]
    envelope = dict(plate_max_diameter_m=.0031,min_shank_diameter_m=.0024)
    fit = dict(correction["fit"],washer_seating_envelope=envelope)
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059])
    poses,masses = read("mount-poses"),read("flex-masses")
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    results = []
    for length in (101.,102.):
        plate = Pos(*(center[1:]*1000))*Rectangle(length,36)
        # At zero rotation, matching +0.10 mm errors place the two bores
        # on one axis. Only this bore intersects the projected washer.
        location = Pos(14.1,7)
        bore = location*Circle(1.55)
        for inner in (3.2,3.6):
            washers = dict(outer_diameter_m=.008,inner_diameter_m=inner/1000,
                           thickness_m=.0008,density_kg_m3=7850.,face="+x")
            block = dict(stock,center_m=center.tolist(),dimensions_m=[.0102,length/1000,.036],
                         washers_x=washers)
            r = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,fixture_block=block),
                                    fastener_fit=fit)["static_holding"]
            w = r["fastener_fit"]["washer_seating_envelope"]
            annulus = Circle(4)-Circle(inner/2)
            offsets = []
            for offset in (0.,.05,.06,1000*w["total_washer_float_m"]):
                ring = Pos(14.1+offset,7)*annulus
                supported = (ring & (plate-bore)).area
                edge_loss = max(0.,annulus.area-(ring & plate).area)
                bore_loss = (ring & bore).area
                np.testing.assert_allclose(supported+edge_loss+bore_loss,annulus.area,atol=1e-7,rtol=0)
                offsets.append(dict(offset_mm=offset,supported_mm2=supported,
                                    edge_loss_mm2=edge_loss,bore_loss_mm2=bore_loss))
            results.append(dict(length_mm=length,inner_mm=inner,area_mm2=annulus.area,
                               edge_mm=1000*w["minimum_edge_margin_m"],
                               inner_margin_mm=1000*w["minimum_inner_support_margin_m"],
                               neighbor_mm=1000*w["minimum_pair_margin_m"],offsets=offsets))
    return results


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
