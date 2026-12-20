"""Complete station 02 at the upper wall with the frozen schedule."""
import json

from . import embodiment_wall_profile_station_upper as runner

PARENT_FILE = "embodiment-wall-profile-evidence-v6.json"
PARENT_SHA = "b057f122f0d52cf39671ad3b2c72b2279817216e2a3a1cbd683f367d3f4c4193"
TASK = runner.transfer.station.TASK
TASK_SHA = runner.transfer.station.TASK_SHA
CELLS = (("matched", .5), ("torque_only", 0.))


def study():
    return runner.study(wall_mm=5.98, parent_file=PARENT_FILE, parent_sha=PARENT_SHA,
                        schema="daedalus.wall_profile_second_upper.v1", task_id=TASK, task_sha=TASK_SHA, cells=CELLS)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
