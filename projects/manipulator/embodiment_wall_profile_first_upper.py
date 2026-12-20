"""Complete the station 01 upper wall with matched half-bin and torque-only zero replays."""
import json

from . import embodiment_wall_profile_station_upper as runner

PARENT_FILE = "embodiment-wall-profile-evidence-v5.json"
PARENT_SHA = "08fabde73e931eb4b235e266c200d52497ec80f83b6b367e8a437005132bf3b5"
TASK = runner.transfer.bias.prior.pilot.TASK
TASK_SHA = runner.transfer.bias.prior.pilot.TASK_SHA
CELLS = (("matched", .5), ("torque_only", 0.))


def study():
    return runner.study(wall_mm=5.98, parent_file=PARENT_FILE, parent_sha=PARENT_SHA,
                        schema="daedalus.wall_profile_first_upper.v1", task_id=TASK, task_sha=TASK_SHA, cells=CELLS)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
