"""Hold-entry oracle correction from the matched-reset, underestimated outbound arrival."""
import json
from . import embodiment_behavior_clone_detour_reset_payload as prior

SOURCE=("embodiment-behavior-clone-detour-reset-payload-v1.json",
        "b6ad7e30718bf0c998d57104de70133b442d8d6995f7879e8f8ab79106d13447")


def study():
    continuation=prior.matrix.reset.matched.timing.timing.prior
    out=continuation.outbound
    fb=out.plant.prior.fb
    read=fb.dynamics.load
    source=read(*SOURCE)
    run=source["run"]
    if (source["physical_payload_kg"],source["controller_payload_kg"],run["payload_kg"])!=(.275,.25,.275):
        raise ValueError("Unexpected parent masses")
    geometry=next(c for c in read(*out.plant.SOURCE)["candidates"] if c["section_design_sha256"]==run["section_sha256"])
    config=dict(physical_payload_kg=.275,controller_payload_kg=.275,controller_sha256=run["section_sha256"],
                nominal_rigid_properties_sha256=run["rigid_properties_sha256"],frozen_integral_rad_s2=run["frozen_integral_rad_s2"],
                cases=dict(composite=dict(actual_final=run["arrival"],motion=run["motion"])))
    hold=continuation.composite_hold(config,geometry,read(*out.leg.extension.SOURCE),composite_controller=True)
    previous=run["hold"]
    if (hold["initial_state"]!=previous["initial_state"] or hold["carried_integral_rad_s2"]!=previous["carried_integral_rad_s2"]
            or hold["poses"][0]!=previous["poses"][0] or hold["commands"][0]["integral_rad_s2"]!=previous["commands"][0]["integral_rad_s2"]):
        raise ValueError("State, target or integral changed at intervention")
    if source["comparison"]["underestimate"]!=prior.matrix.metrics(run["motion"],previous):
        raise ValueError("Frozen comparison differs")
    evidence={k:run[k] for k in ("motion","commands","arrival","frozen_integral_rad_s2","command_reference_sha256")}
    return fb.bc.seal(dict(schema="daedalus.bc_detour_reset_recovery.v1",source_sha256=SOURCE[1],
        outbound_sha256=fb.bc._digest(evidence),section_sha256=run["section_sha256"],
        physical_payload_kg=.275,controller_outbound_kg=.25,controller_hold_kg=.275,
        comparison=dict(**source["comparison"],hold_entry_oracle=prior.matrix.metrics(run["motion"],hold)),hold=hold,
        scope="Reuse full 250 g controller outbound archive, including actual simulated q, velocity and carried "
        "integral. Switch only the inverse-dynamics payload before the first hold command. Matched "
        "geometry and original gains, gates and deadline. Oracle assumes immediate exact mass knowledge; "
        "no estimator, recovery beyond 72 updates, physical sensor or hardware result."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
