"""Cross two measurement resolutions per estimator channel while holding servo sensing fixed."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import itertools
import json
import math

from .embodiment_encoder_sensitivity import ROOT, WINDOW, estimate, hold_summary, predict, qualified_designs, quantize, replay

ARCHIVE_SHA256 = "9cfd207674779292bfe51e3066f62ddccedef7d055f366725495065b5730285a"
LEVELS = tuple(itertools.product((16,12),(.001,.01)))


def source():
    raw = (ROOT/"embodiment-encoder-sensitivity-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError("Encoder control digest mismatch")
    return json.loads(raw)


def history_digest(history):
    channels = ("start_s","end_s","q_rad","qd_rad_s","applied_nm")
    raw = json.dumps([[row[k] for k in channels] for row in history],allow_nan=False,separators=(",",":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def run_case(level):
    bits,velocity_step = level
    prior = source()
    _,choice,arm,design = next(row for row in qualified_designs() if row[0]=="candidate")
    if choice["design_sha256"]!=prior["design_sha256"]:
        raise ValueError("Frozen design mismatch")
    step = 2*math.pi/(2**bits)
    stats = {}
    def fit(history):
        samples = history[-(WINDOW+1):]
        stats["input_history_sha256"] = history_digest(samples)
        stats.update(estimate(arm,quantize(samples,step,velocity_step)))
        if stats["mass_kg"] is None:
            raise ValueError("Insufficient measurement sensitivity")
        return stats["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=96,hold_mass_estimator=fit)
    out = hold_summary(arm,design,run,{"terminal":prior["quantized_hold"]["hold_samples"][0]})
    return format_case(bits,velocity_step,stats,out,"replayed")


def format_case(bits,velocity_step,stats,out,origin):
    return dict(position_bits=bits,position_step_rad=2*math.pi/(2**bits),velocity_step_rad_s=velocity_step,
                source=origin,estimation=stats,status=out["status"],hold_clip_counts=out["hold_clip_counts"],
                hold_rms_position_m=out["hold_rms_position_m"],at_3s=out["at_3s"])


def effects(cases):
    indexed = {(r["position_bits"],r["velocity_step_rad_s"]):r for r in cases}
    def difference(a,b):
        return dict(mass_change_kg=b["estimation"]["mass_kg"]-a["estimation"]["mass_kg"],
                    terminal_position_norm_change_m=b["at_3s"]["position_norm_m"]-a["at_3s"]["position_norm_m"])
    return dict(coarsen_position=[dict(velocity_step_rad_s=v,**difference(indexed[16,v],indexed[12,v]))
                                  for v in (.001,.01)],
                coarsen_velocity=[dict(position_bits=p,**difference(indexed[p,.001],indexed[p,.01]))
                                  for p in (16,12)])


def study():
    prior = source()
    with ProcessPoolExecutor(max_workers=3) as pool:
        cases = list(pool.map(run_case,LEVELS[:-1]))
    if len({r["estimation"]["input_history_sha256"] for r in cases})!=1:
        raise ValueError("Replayed measurement histories differ")
    if abs(cases[0]["estimation"]["mass_kg"]-prior["estimates"][1]["mass_kg"])>1e-11:
        raise ValueError("Fine-grid replay differs from archived estimator")
    cases.append(format_case(12,.01,prior["estimates"][-1],prior["quantized_hold"],"archived"))
    return dict(schema="daedalus.encoder_cross.v1",source_sha256=ARCHIVE_SHA256,design_sha256=prior["design_sha256"],
                physical_payload_kg=.55,initial_model_kg=.5,controller_hz=96,plant_hz=192,score_hz=48,
                case_scope="Candidate arm. Independent quantization of delayed estimator position and velocity only. "
                           "All four levels use the same transfer, clipped torques, hold and servo sensing.",
                cases=cases,paired_differences=effects(cases))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
