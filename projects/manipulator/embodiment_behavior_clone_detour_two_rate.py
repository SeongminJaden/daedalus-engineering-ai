"""Plant-step refinement on the near-threshold early-update first hold."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_two_mass as two

SOURCE=("embodiment-behavior-clone-detour-two-mass-v1.json",
        "abda2a5e1dab40ae911b8a48f3782ff3dbcf8f076a3f7242085f32450bdedcbb")
fit=two.early.fit
fb=fit.fb


def run(hz):
    if hz not in (192,384):
        raise ValueError('Unsupported plant rate')
    arm=fit.access.tare.beam.section_arm(fit.access.loaded.model.source.matched.inputs()[-2],(50,70,3))
    receipt={}
    def update(q,tau):
        if receipt or q.shape!=(3,6) or tau.shape!=(2,6):
            raise ValueError("Unexpected estimator prefix")
        receipt.update(fit.estimate(arm,q,tau,1/48))
        receipt["prefix_sha256"]=fb.bc._digest([q.tolist(),tau.tolist()])
        return receipt["estimate_kg"]
    steps=hz//48
    motion=fit.known.hold.leg.run(3,plant_payload_kg=.275,payload_update=(2,update),steps=steps)
    hold=fit.known.hold.run(3,damping=13.2,arrival=motion,plant_payload_kg=.275,
                            controller_payload_kg=receipt["estimate_kg"],steps=steps)
    p=hold["poses"][60]
    if p["tick"]!=60:
        raise ValueError("Missing aligned tick 60")
    return dict(fit=receipt,plant_payload_kg=.275,motion=motion,hold=hold,tick_60_speed_m_s=p["tcp_speed_m_s"],
                tick_60_speed_margin_m_s=.001-p["tcp_speed_m_s"],metrics=two.metrics(dict(
                    fit=receipt,plant_payload_kg=.275,motion=motion,hold=hold)))


def study():
    frozen=fb.dynamics.load(*SOURCE)["cases"]["3mm"]["275"]
    with ProcessPoolExecutor(max_workers=2) as pool:
        rates=dict(zip(("192","384"),pool.map(run,(192,384)),strict=True))
    if any(frozen[k]!=rates["192"][k] for k in ("fit","motion","hold")):
        raise ValueError("Coarse replay differs from archived trial")
    if rates["192"]["motion"]["initial_state"]!=rates["384"]["motion"]["initial_state"]:
        raise ValueError("Different release state")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_two_rate.v1",source_sha256=SOURCE[1],cases=rates,
        control_hz=48,deadline=72,scope="Same 3 mm plant and 275 g load, controller initial 250 g, fixed control "
        "clock and midpoint plant integration with four or eight substeps. Each mass fit uses only its own "
        "three sampled positions and two applied commands. Two numerical resolutions do not establish convergence."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
