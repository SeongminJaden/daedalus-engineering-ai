"""Screen underhead lengths for a flush tapped alternative to the clearance flange."""
import json
from pathlib import Path

from projects.manipulator.drive_mount_gravity import _pocket_axial


def study(data):
    plate = json.loads((data/"offset-grip-plate-limits.json").read_text())
    block = dict(dimensions_m=[.0102,.101,.036],washers_x=dict(thickness_m=.0008))
    axial = dict(plate_thickness_limits_m=[.01015,.01025],washer_thickness_limits_m=[.00076,.00084],
                 min_remaining_floor_m=.00985,min_washer_projection_m=.00045)
    tapped = dict(usable_thread_start_m=.0003,usable_thread_end_m=.0055,blind_hole_depth_m=.006,
                  tip_thread_runout_m=.0003,min_engagement_m=.004,min_bottom_clearance_m=.0005)
    rows = []
    for cut in plate["rows"]:
        if not cut["seated"]:
            continue
        depth = cut["depth_mm"]
        limits = [round((depth+d)/1000,9) for d in (-.025,.025)]
        for length in range(14,19):
            bolt = dict(tapped,underhead_length_limits_m=[(length*10+d)/10000 for d in (-1,1)])
            result = _pocket_axial(block,dict(axial,pocket_depth_limits_m=limits,bolt=bolt))
            stack = [result[f"rear_datum_to_washer_top_{k}_m"]*1000 for k in ("min","max")]
            if stack!=cut["rear_to_top_mm"]:
                raise ValueError("Plate stack changed")
            b = result["bolt"]
            rows.append(dict(depth_mm=depth,length_mm=length,stack_mm=stack,
                             min_engagement_mm=b["minimum_engagement_m"]*1000,
                             min_clearance_mm=b["minimum_bottom_clearance_m"]*1000,
                             passes=result["passes"]))
    return dict(tapped=tapped,length_tolerance_mm=.1,rows=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
