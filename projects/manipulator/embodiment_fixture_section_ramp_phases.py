"""Partition the two frozen payload adoption replays into shared plant-tick windows."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_ramp import ref, run_case, TASK

RAMP_SHA = "dee07a6fe9af88c1ba32c67fc6a53913f17294ef28eea85d22d65db778acaa02"
PHASES = (("before_fit",0,98), ("adoption_window",98,106),
          ("remaining_transfer",106,384), ("hold",384,768))


def measure(updates):
    return run_case(updates, phases=PHASES)


def study():
    source = ref.frozen("embodiment-fixture-section-ramp-v1.json", RAMP_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(measure, (1,4)))
    cases = {}
    for label, result in zip(("immediate","ramp"), trials, strict=True):
        phases = result.pop("phases")
        if result != source[label] or result["sample_count"] != PHASES[-1][2]:
            raise ValueError("Rigid or whole-trace structural replay differs from frozen run")
        cases[label] = phases
    fixed = cases["immediate"]["before_fit"]
    if fixed != cases["ramp"]["before_fit"]:
        raise ValueError("Pre-fit structural responses differ")
    return dict(schema="daedalus.fixture_section_ramp_phases.v1", task_id=TASK, velocity_phase=.5,
                source_sha256=RAMP_SHA, windows_inclusive_exclusive_ticks=PHASES,
                specified_support_nm_rad=source["specified_support_nm_rad"], budget_m=source["budget_m"],
                cases=cases, exact_archived_replay=True, prefix_sha256=trials[0]["prefix_sha256"],
                fixed_prefix_minimum_nm_rad=fixed["minimum_nm_rad"],
                adoption_alone_ruled_out_at_specified_support=not fixed["specified_support_passes"],
                scope="One-way equivalent-static response at 192 Hz sample starts. Both schedules use "
                      "the same four-update comparison window. Fixed prefix constrains every later-only "
                      "change; passing this prefix alone cannot qualify a complete trajectory.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
