"""Extend checkpoint four with the two missing station 02 midpoint conditions."""
from . import embodiment_wall_profile_second_midpoint as midpoint
from .embodiment_wall_profile_evidence_extension import Batch, v1

PRIMARY_FILE = "embodiment-wall-profile-second-midpoint-v1.json"
PRIMARY_SHA = "89daaebb533fbd271a5d42be162dc30990b25d6b85f1985ac28058b778ef4aa1"
BATCH = Batch(5, midpoint.PARENT_FILE, midpoint.PARENT_SHA, PRIMARY_FILE, PRIMARY_SHA,
              midpoint.TASK, midpoint.TASK_SHA, 5.96, midpoint.CELLS)
study = BATCH.load


if __name__ == "__main__":
    v1.cli(study, __doc__)
