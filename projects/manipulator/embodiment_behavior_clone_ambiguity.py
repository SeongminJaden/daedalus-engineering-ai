"""Continuous minimax ambiguity threshold for the four static torque readings."""
from fractions import Fraction
import json
import numpy as np
from . import embodiment_behavior_clone_preflight as preflight

fb = preflight.fb
SOURCE = "embodiment-behavior-clone-preflight-v1.json"
SOURCE_SHA = "42bdefef8899b3ff0debdf4beef0309e4fb836aa5e90eef5a1a78e343b20ba36"


def certificate(observed, wrong_tare, sensitivity):
    # Treat stored binary64 values as exact inputs. A joint offset cancels on differencing.
    def difference(matrix,j):
        return Fraction(float(matrix[1][j]))-Fraction(float(matrix[0][j]))
    a = [difference(sensitivity,j) for j in (0,1)]
    b = [difference(observed,j)-difference(wrong_tare,j) for j in (0,1)]
    if not all(a):
        raise ValueError("Both recorded channels must distinguish payload mass")
    # Each fitted-mass interval grows by 4e/|a|: 2e for observation differences
    # and 2e for differences of residuals accepted by the alternate model.
    centers = [v/s for v,s in zip(b,a)]
    bound = max(abs(centers[0]-centers[1])/(4/abs(a[0])+4/abs(a[1])),
                -centers[0]*abs(a[0])/4, -centers[1]*abs(a[1])/4)
    mass = max(Fraction(0),*(c-4*bound/abs(s) for c,s in zip(centers,a)))
    residual = [v-s*mass for v,s in zip(b,a)]
    assert max(map(abs,residual))==4*bound
    perturbation = np.array([[float(r/4) for r in residual],[-float(r/4) for r in residual]])
    return bound, mass, perturbation


def study():
    source = fb.dynamics.load(SOURCE,SOURCE_SHA)
    signals = fb.dynamics.load(preflight.SIGNALS,source["signal_sha256"])
    cal = fb.dynamics.load(preflight.tare.access.SOURCE,signals["calibration_sha256"])
    s = np.array([h["sensitivity_nm_per_kg"] for h in cal["holds"]])
    rows = [r for r in signals["calibration_cases"] if r["physical_wall_mm"]==r["tare_wall_mm"]]
    tares = {r["tare_wall_mm"]:np.array(r["tare_nm"]) for r in rows}
    cases = {}
    for row in rows:
        wall = row["physical_wall_mm"]
        wrong = 5-wall
        observed = np.array(row["sensor_nm"])
        threshold,mass,shift = certificate(observed,tares[wrong],s)
        e = float(threshold)
        smaller = threshold-Fraction(1,1000000)
        witness = observed+shift
        test = preflight.select(witness,tares,s,e)
        below = preflight.select(observed+shift*float(smaller/threshold),tares,s,float(smaller))
        if test["status"]!="ambiguous" or below["selected_wall_mm"]!=wall:
            raise ValueError("Forward selector did not reproduce witness or negative control")
        cases[str(wall)] = dict(alternative_wall_mm=wrong,minimum_bound_nm=e,exact_bound_nm=str(threshold),
            alternative_payload_kg=float(mass),sensor_perturbation_nm=shift.tolist(),witness_readings_nm=witness.tolist(),
            at_bound=test,smaller_bound_nm=float(smaller),smaller_witness_selector=below,
            smaller_bound_certificate_gap_nm=float(4*(threshold-smaller)))
    return fb.bc.seal(dict(schema="daedalus.bc_preflight_ambiguity.v1",source_sha256=SOURCE_SHA,cases=cases,
        registered_sensor_bound_nm=source["nominal_error_nm"],scope="Continuous independent box about each "
        "archived physical wall's four readings. Same error magnitude bounds perturbations and alternate-model "
        "sensor residuals. Each channel has its own unknown constant offset and both share a nonnegative payload. "
        "For each alternative mass, nominal torque-difference residual magnitude must be at most four times "
        "the bound in each channel. Intersecting the resulting mass intervals gives the exact threshold on "
        "stored binary inputs. Equal and opposite perturbations split the limiting residual between sensor "
        "and alternative fit. The selector uses its existing floating-point rounding guard. No hardware inference."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
