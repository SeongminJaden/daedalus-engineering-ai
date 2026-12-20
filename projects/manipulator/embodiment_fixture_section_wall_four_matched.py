"""Recover matched four-update intervals and combine with the frozen low-reading verdicts."""
import json

from . import embodiment_fixture_section_wall_four as four
from .embodiment_fixture_section_wall_recovery_matched import reconcile as reconcile_readings

LOW_SHA="1ccdcfbe2648dccda896ea14736b4f359f6b5501c73f6b460f2d74c36195da5b"


def reconcile(prior,current):
    for d in (prior,current):
        if (d["updates"],d["actual_mm"],d["task_sha256"],d["source_sha256"])!=(
                4,5.90,four.recovery.TASK_SHA,[four.recovery.TRADE_SHA,four.THREE_SHA,four.recovery.HIGH_SHA,four.GEOMETRY_SHA]):
            raise ValueError("Incorrect four-update station 02 archive")
    result=reconcile_readings(prior,current)
    return dict(result,schema="daedalus.fixture_section_wall_four_matched.v1",prior_low_sha256=LOW_SHA)


def study():
    prior=four.recovery.ref.frozen("embodiment-fixture-section-wall-four-v1.json",LOW_SHA)
    return reconcile(prior,four.study(reading=5.90))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
