"""Zero-origin station 02 transfer, paired with the archived half-origin results."""
import json
from .embodiment_fixture_section_adoption_transfer import ref, study as transfer

HALF_SHA="c1d2ad48b8ffbbd4499d82e79455ceeadd3ee31cace6ab66b64932953828643d"


def study():
    half=ref.frozen("embodiment-fixture-section-adoption-transfer-v1.json",HALF_SHA)
    zero=transfer(phase=0.)
    for key in ("source_sha256","three_nominal_stiffness_nm_rad","archived_four_nominal_stiffness_nm_rad","task_id","actual_mm"):
        if zero[key]!=half[key]:
            raise ValueError("Zero and half origins use different frozen protocols")
    comparisons=[]
    for a,b in zip(zero["cases"],half["cases"],strict=True):
        if a["indicated_mm"]!=b["indicated_mm"]:
            raise ValueError("Unmatched wall reading")
        az,bh=(c["three_updates"]["run"] for c in (a,b))
        valid=all(run["status"]=="completed" and run["at_4s"] is not None for run in (az,bh))
        comparisons.append(dict(indicated_mm=a["indicated_mm"],
                                zero_minus_half_terminal_m=(az["at_4s"]["position_norm_m"]-bh["at_4s"]["position_norm_m"]) if valid else None,
                                zero_minus_half_transfer_rms_m=az["transfer_position_rms_m"]-bh["transfer_position_rms_m"] if valid else None))
    return dict(zero,schema="daedalus.fixture_section_adoption_zero.v1",half_origin_sha256=HALF_SHA,
                origin_comparisons_three_updates=comparisons)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
