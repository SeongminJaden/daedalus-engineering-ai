import json
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_matched_geometry as model


def test_matched_geometry_only_and_direct_command_reconstruction():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-matched-geometry-v1.json"
    row=json.loads(path.read_text())
    hold=model.timing.timing.prior
    out=hold.outbound
    read=out.plant.prior.fb.dynamics.load
    prev=read(*model.SOURCE)
    fixed=prev["outbound"]
    for k in ("command_reference_sha256","initial_state","frozen_integral_rad_s2"):
        assert row[k]==fixed[k]
    assert row["stock_controller_comparison"]==prev["comparison"]["composite_from_start"]
    assert row["max_unclipped_command_start_accel_error_rad_s2"]<1e-8
    geo=next(g for g in read(*out.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    base=out.leg.hold.access.loaded.model.source.matched.inputs()[-2]
    arm=out.leg.hold.access.tare.beam.section_arm(base,geo["dimensions_mm"])
    q,v=(np.array(row["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    m,g,c=out.plant.plant_terms(arm,q,v,geo["cases"]["nominal"],.275)
    first=row["commands"][0]
    np.testing.assert_allclose(m@first["demanded_acceleration_rad_s2"]+g+c,first["requested_nm"],atol=1e-12)
    assert first["applied_nm"]!=fixed["cases"]["composite"]["applied_commands_nm"][0]
    actual=row["hold"]
    assert actual["poses"][0]==dict(tick=0,**row["arrival"])
    assert actual["carried_integral_rad_s2"]==row["frozen_integral_rad_s2"]
    protocol=read(*out.leg.extension.SOURCE)
    assert out.leg.hold.combined.windows(actual["poses"],actual["commands"],protocol["command_residual_limit_nm"])==actual["first_end_ticks"]
