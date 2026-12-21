"""One causal model update at first-hold entry after fixed-compensation motion."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_mass_fit as fit

SOURCE=("embodiment-behavior-clone-detour-mass-fit-v1.json",
        "c41e910dfc7bc54c9d5370a96761bfb6d1736ed63503367c77ae683ee3923e82")
ORACLE=("embodiment-behavior-clone-detour-known-payload-v1.json",
        "31c33eb625123525e851b73fc33124f2a51dbcc6aad30fe4bc4db35bed8365af")
fb=fit.fb


def run(wall):
    fixed=fb.dynamics.load(*fit.SOURCE)
    receipt=fb.dynamics.load(*SOURCE)
    oracle=fb.dynamics.load(*ORACLE)
    if receipt["source_sha256"]!=fit.SOURCE[1] or oracle["source_sha256"]!=fit.SOURCE[1]:
        raise ValueError("Changed outbound control lineage")
    arm=fit.access.tare.beam.section_arm(fit.access.loaded.model.source.matched.inputs()[-2],(50,70,wall))
    rows={}
    for key in ("225","275"):
        trial=fixed["cases"][f"{wall}mm"][key]
        motion=trial["motion"]
        pos=motion["motion"]["control_tick_q_rad"]
        torque=motion["applied_commands_nm"]
        obs=fb.bc._digest([pos,torque])
        matched=[r for r in receipt["cases"] if r["observations_sha256"]==obs]
        if len(matched)!=1 or len(pos)!=26 or len(torque)!=25:
            raise ValueError("Incomplete or unmatched pre-hold observations")
        prediction=fit.estimate(arm,pos,torque,1/48)
        mass=prediction["estimate_kg"]
        if mass is None or mass!=matched[0]["estimate_kg"]:
            raise ValueError("Outbound estimate did not reproduce")
        result=fit.known.hold.run(wall,damping=13.2,plant_payload_kg=trial["plant_payload_kg"],
                                  controller_payload_kg=mass,arrival=motion)
        base=trial["hold"]
        if any(result[k]!=base[k] for k in ("initial_state","carried_integral_rad_s2")):
            raise ValueError("Changed outbound handoff")
        known=oracle["cases"][f"{wall}mm"][key]["hold"]
        comparisons={}
        for label,r in (("fixed",base),("delayed",result),("known_at_start",known)):
            comparisons[label]=dict(status=r["status"],end_ticks=r["first_end_ticks"],
                final_error_m=r["poses"][-1]["position_error_m"],final_speed_m_s=r["poses"][-1]["tcp_speed_m_s"],
                observed_ticks=len(r["commands"]),torque_headroom_nm=r["torque_headroom_nm"])
        rows[key]=dict(plant_payload_kg=trial["plant_payload_kg"],controller_hold_kg=mass,
                       observations_sha256=obs,hold=result,comparisons=comparisons)
    return rows


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_delayed_mass.v1",source_sha256=SOURCE[1],
        fixed_sha256=fit.SOURCE[1],oracle_sha256=ORACLE[1],controller_outbound_kg=.25,
        hold_deadline_ticks=72,cases=cases,scope="Apply the fitted mass only after all 25 motion commands and "
        "the arrival observation are available. Keep actual fixed-compensation q/v and integral. Residual scoring "
        "uses plant gravity as a simulation diagnostic. No quantization, added readout latency, return or full-cycle claim."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
