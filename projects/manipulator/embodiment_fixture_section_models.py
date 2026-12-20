"""Heavy-plant controller-geometry factorial over the first 49 updates."""
from concurrent.futures import ProcessPoolExecutor
import json
from .embodiment_fixture_section_tracking import SECTIONS,ref,trial

PREFIX_SHA="294de2c2148037aa1ae6c44df5128b8b037d1142a535cb733a4bddf83de09e38"


def replay(flags):
    predictor,torque=flags
    return trial(SECTIONS[-1],prefix_updates=49,predictor_uses_plant=predictor,torque_uses_plant=torque)


def study():
    spec=ref.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    prior=ref.frozen("embodiment-fixture-section-prefix-v1.json",PREFIX_SHA)
    controls=((False,False),(True,False),(False,True),(True,True))
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs=list(pool.map(replay,controls))
    if runs[0]!=prior["heavy"]:
        raise ValueError("Both-reference control differs from frozen prefix")
    cases=[]
    for (p,t),r in zip(controls,runs,strict=True):
        if r["last_scored_time_s"]!=.5 or r["observations"]!=25 or r["fit"] is not None:
            raise ValueError("Unmatched scoring horizon or unexpected mass adaptation")
        cases.append(dict(predictor_section_mm=SECTIONS[-1 if p else 0],torque_section_mm=SECTIONS[-1 if t else 0],result=r))
    base,predictor,torque,both=[r["transfer_position_rms_m"] for r in runs]
    return dict(schema="daedalus.fixture_section_models.v1",source_sha256=PREFIX_SHA,task_sha256=prior["task_sha256"],
                plant_section_mm=SECTIONS[-1],command_and_estimator_section_mm=SECTIONS[0],controller_payload_kg=spec["controller"]["nominal_payload_kg"],
                plant_payload_kg=spec["evaluator_only"]["physical_payload_kg"],cases=cases,reference_control_verified=True,
                position_rms_contrasts_m=dict(predictor_only_minus_reference=predictor-base,
                torque_only_minus_reference=torque-base,both_minus_reference=both-base,
                interaction=(both-torque)-(predictor-base)),
                scope="Same heavy rigid plant, reference spline, delayed observation schedule and gains. Geometry "
                      "changes independently in predictor and inverse-dynamics feedback. 25 common scores to 0.5 s; "
                      "travel assessed through update 49 or first detected violation. No full-transfer conclusion.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
