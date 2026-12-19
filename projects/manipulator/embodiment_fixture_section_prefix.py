"""Compare frozen-controller tracking over identical times before the first travel violation."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
from .embodiment_fixture_section_tracking import SECTIONS,trial,ref

PRIOR="3013103856a50bf71ccf701475dcd94f0935aa906fe421532ee55e5e21f9a97e"


def study():
    old=ref.frozen("embodiment-fixture-section-tracking-v1.json",PRIOR)
    heavy=old["cases"][1]
    with ProcessPoolExecutor(max_workers=2) as pool:
        reference,changed=pool.map(partial(trial,prefix_updates=heavy["updates"]),(SECTIONS[0],SECTIONS[-1]))
    if any(changed[k]!=v for k,v in heavy.items()):
        raise ValueError("Heavy replay differs from previous archive")
    if any(r["last_scored_time_s"]!=.5 or r["observations"]!=25 for r in (reference,changed)):
        raise ValueError("Expected identical 48 Hz scoring times through 0.5 s")
    if reference["first_violation"] is not None or changed["first_violation"] is None:
        raise ValueError("Unexpected prefix failure")
    return dict(schema="daedalus.fixture_section_prefix.v1", tracking_source_sha256=PRIOR,
                controller_design_sha256=old["controller_design_sha256"],task_sha256=old["task_sha256"],
                task_id=old["task_id"],reference=reference,heavy=changed,
                heavy_minus_reference_position_rms_m=changed["transfer_position_rms_m"]-reference["transfer_position_rms_m"],
                scope="25 Cartesian scores including the initial pose at 48 Hz through 0.5 s. Reference "
                      "stops at the chosen prefix. Travel checked at plant substep endpoints; continuous "
                      "time of first contact is not identified.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
