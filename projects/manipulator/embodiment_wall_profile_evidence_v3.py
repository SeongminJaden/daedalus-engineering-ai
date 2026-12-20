"""Extend checkpoint two with station 02 midpoint transfers."""
from . import embodiment_wall_profile_station_midpoint as midpoint
from .embodiment_wall_profile_evidence_extension import Batch, v1

PRIMARY_FILE="embodiment-wall-profile-station-midpoint-v1.json"
PRIMARY_SHA="bb8db5abcd31e64fdb3d1d4e6c0010f83229833d000ea382ecbca15e706b0b2c"
BATCH=Batch(3, midpoint.PARENT_FILE, midpoint.PARENT_SHA, PRIMARY_FILE, PRIMARY_SHA,
            midpoint.upper.transfer.station.TASK, midpoint.upper.transfer.station.TASK_SHA, 5.96, midpoint.upper.CELLS)
study=BATCH.load


if __name__=="__main__":
    v1.cli(study,__doc__)
