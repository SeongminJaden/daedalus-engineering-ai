"""Extend checkpoint three with the two missing station 01 midpoint conditions."""
from . import embodiment_wall_profile_first_midpoint as midpoint
from .embodiment_wall_profile_evidence_extension import Batch, v1

PRIMARY_FILE="embodiment-wall-profile-first-midpoint-v1.json"
PRIMARY_SHA="09390f21941661492ca87f9a371d71c316ec3ed8b576bd476d72585da5037e7a"
BATCH=Batch(4,midpoint.PARENT_FILE,midpoint.PARENT_SHA,PRIMARY_FILE,PRIMARY_SHA,
            midpoint.TASK,midpoint.TASK_SHA,5.96,midpoint.CELLS)
study=BATCH.load


if __name__=="__main__":
    v1.cli(study,__doc__)
