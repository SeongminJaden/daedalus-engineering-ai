"""Complete the station 02 midpoint with matched half-bin and torque-only zero replays."""
import json

from . import embodiment_wall_profile_station_upper as runner

PARENT_FILE = "embodiment-wall-profile-evidence-v4.json"
PARENT_SHA = "99ae7c7c3a52a1ac122c6154e5bba034b25c751660008d94fe8ad110fc6df3bd"
TASK = runner.transfer.station.TASK
TASK_SHA = runner.transfer.station.TASK_SHA
CELLS = (("matched", .5), ("torque_only", 0.))


def study():
    return runner.study(wall_mm=5.96, parent_file=PARENT_FILE, parent_sha=PARENT_SHA,
                        schema="daedalus.wall_profile_second_midpoint.v1", task_id=TASK, task_sha=TASK_SHA, cells=CELLS)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
