"""Complete the station 01 midpoint with matched half-bin and torque-only zero replays."""
import json

from . import embodiment_wall_profile_station_upper as runner

PARENT_FILE="embodiment-wall-profile-evidence-v3.json"
PARENT_SHA="79428fe45d8a105d18e4931d57834dc01daf73fce2f65dc1002885f16cefd883"
TASK=runner.transfer.bias.prior.pilot.TASK
TASK_SHA=runner.transfer.bias.prior.pilot.TASK_SHA
CELLS=(("matched",.5),("torque_only",0.))


def study():
    return runner.study(wall_mm=5.96,parent_file=PARENT_FILE,parent_sha=PARENT_SHA,
                        schema="daedalus.wall_profile_first_midpoint.v1",task_id=TASK,task_sha=TASK_SHA,cells=CELLS)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
