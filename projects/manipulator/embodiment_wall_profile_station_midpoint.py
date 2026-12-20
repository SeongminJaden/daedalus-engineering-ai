"""Replay station 02 midpoint transfers using the v2 evidence checkpoint."""
import json

from . import embodiment_wall_profile_station_upper as upper

PARENT_FILE="embodiment-wall-profile-evidence-v2.json"
PARENT_SHA="5a1b7d81674ac2702417d906a2af47a462c7c1db42691f5b7c8f17c14aa973c6"


def study():
    return upper.study(wall_mm=5.96,parent_file=PARENT_FILE,parent_sha=PARENT_SHA,
                       schema="daedalus.wall_profile_station_midpoint.v1")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
