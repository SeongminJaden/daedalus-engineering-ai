"""Extend checkpoint five with the two missing station 01 upper-wall conditions."""
from . import embodiment_wall_profile_first_upper as upper
from .embodiment_wall_profile_evidence_extension import Batch, v1

PRIMARY_FILE = "embodiment-wall-profile-first-upper-v1.json"
PRIMARY_SHA = "2d36318e95903b6b7553fac994126b7c594fffed198973f688820fd450bce44e"
BATCH = Batch(6, upper.PARENT_FILE, upper.PARENT_SHA, PRIMARY_FILE, PRIMARY_SHA,
              upper.TASK, upper.TASK_SHA, 5.98, upper.CELLS)
study = BATCH.load


if __name__ == "__main__":
    v1.cli(study, __doc__)
