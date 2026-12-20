"""Extend the immutable v1 evidence index with two station 02 upper-endpoint observations."""
from . import embodiment_wall_profile_station_upper as upper
from .embodiment_wall_profile_evidence_extension import Batch, v1

PRIMARY_FILE="embodiment-wall-profile-station-upper-v1.json"
PRIMARY_SHA="4961893892ba7e87651d6634112977043c72724eb8df4dd0400f822b1020ce28"
BATCH=Batch(2, upper.PARENT_FILE, upper.PARENT_SHA, PRIMARY_FILE, PRIMARY_SHA,
            upper.transfer.station.TASK, upper.transfer.station.TASK_SHA, 5.98, upper.CELLS)

extend=BATCH.extend
study=BATCH.load


if __name__=="__main__":
    v1.cli(study,__doc__)
