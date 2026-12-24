"""Apply one pose-indexed 50 µm synthetic TCP perturbation and its reversal to the pinned fit."""
import argparse
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_short_length_estimation as calibration

SHA = "9932df6e4b7c2bf6e54f8f19b531edb06e90fd2904ad0a8e44437d3aab0e15eb"
FACTORY = calibration.factorial.factory
# Registered before evaluation: orthogonal translations for the three fit poses;
# a separately held-out check pose receives a negative-x translation.
NOISE_M = ((.00005,0.,0.),(0.,.00005,0.),(0.,0.,.00005))
CHECK_NOISE_M = (-.00005,0.,0.)


def perturb(observation, vector, sign):
    if sign not in (-1,1):
        raise ValueError("Expected one of the two registered signs")
    return dict(q_rad=observation["q_rad"],tcp_m=(np.array(observation["tcp_m"])+sign*np.array(vector)).tolist())


def fit(nominal, observations, sign):
    if [tuple(row["q_rad"]) for row in observations]!=list(calibration.FIT_Q):
        raise ValueError("Changed fitting pose order")
    noisy=[perturb(o,v,sign) for o,v in zip(observations,NOISE_M,strict=True)]
    return noisy,calibration.estimate(nominal,noisy)


def study(path):
    lib=calibration.factorial.calibration.lengths
    ref=lib.factorial.load(path,SHA)
    nominal=FACTORY._changed_forearm_length(FACTORY.build_arm(),-.02)
    protocol=ref["protocol"]
    seed=protocol["seed_q_rad"]
    rows=[]
    for old in ref["rows"]:
        actual=old["actual_offset_m"]
        plant=lib.candidate(nominal,actual)
        if (FACTORY._digest(plant.model_dump(mode="json"))!=old["actual_design_sha256"] or
                tuple(old["holdout"]["q_rad"])!=calibration.CHECK_Q):
            raise ValueError("Source plant or check pose changed")
        for sign in (1,-1):
            observations,estimate=fit(nominal,old["observations"],sign)
            model=FACTORY._changed_forearm_length(nominal,estimate["delta_m"])
            check=perturb(old["holdout"],CHECK_NOISE_M,sign)
            prediction=forward_kinematics(model,calibration.CHECK_Q).tool_position()
            cases=[]
            for case in old["cases"]:
                goal=case["goal_m"]
                req=lib.source.gate.adapter.make_request(forward_kinematics(plant,seed).tool_position().tolist(),goal)
                if req["request_sha256"]!=case["request_sha256"]:
                    raise ValueError("Changed task input")
                command=case["gate"]["command_m"]
                ik=run=None
                status="abstained"
                if command is not None:
                    ik=FACTORY.retarget(model,seed,command,goal)
                    status="ik_unavailable"
                    if ik["status"]=="converged" and ik["within_limits"]:
                        run=calibration.factorial.mixed(plant,model,seed,ik["q_rad"],goal,protocol)
                        status=run["beam"]["status"]
                cases.append(dict(index=case["index"],goal_m=goal,request_sha256=req["request_sha256"],
                                  gate=case["gate"],ik=ik,run=run,status=status,
                                  noiseless_status=case["status"],noiseless_error_m=case["run"]["rigid"]["terminal_task_error_m"]
                                  if case["run"] else None, nominal_status=case["nominal_control"]["status"],
                                  nominal_error_m=case["nominal_control"]["terminal_error_m"]))
            rows.append(dict(actual_offset_m=actual,sign=sign,fit=estimate,observations=observations,
                             estimated_design_sha256=FACTORY._digest(model.model_dump(mode="json")),
                             actual_plant_sha256=old["actual_design_sha256"],noiseless_fit=old["fit"],
                             clean_check_residual_m=math.dist(old["holdout"]["tcp_m"],prediction),
                             noisy_check_residual_m=math.dist(check["tcp_m"],prediction),
                             noisy_check=check,check_prediction_m=prediction.tolist(),cases=cases))
    return dict(schema="daedalus.short_length_noise.v1",source_sha256=SHA,protocol=protocol,
                frozen_policy_sha256=ref["frozen_policy_sha256"],duration_s=.625,fit_noise_m=NOISE_M,
                check_noise_m=CHECK_NOISE_M,rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("noiseless_report")
    print(json.dumps(study(parser.parse_args().noiseless_report),sort_keys=True,indent=2,allow_nan=False))
