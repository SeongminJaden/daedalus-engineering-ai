import pytest
from projects.manipulator import embodiment_tcp_noise_filter_transfer as study


def observations(filtered):
    trace=[]
    for i,(ref,meas) in enumerate(((1.,.5),(2.,2.25),(3.,2.875))):
        obs=dict(reference_tcp_m=[ref,0,0],measured_tcp_m=[meas,0,0])
        if filtered:
            obs["filtered_tcp_error_m"]=[[.5,0,0],[.125,0,0],[-.0625,0,0]][i]
        trace.append(dict(command={"requested_nm":[0.]},observation=obs))
    return dict(trace=trace+[dict(command=None)])


def test_filter_warm_start_signed_history_and_control():
    study.check_filter_trace(observations(True),True)
    study.check_filter_trace(observations(False),False)
    with pytest.raises(ValueError,match="Unexpected"):
        study.check_filter_trace(observations(True),False)
    r=observations(True)
    r["trace"][1]["observation"]["filtered_tcp_error_m"]=[-.25,0,0]
    with pytest.raises(ValueError,match="tick"):
        study.check_filter_trace(r,True)


def test_noise_seed_not_development_or_training():
    prior=study.io.pinned(study.DEVELOPMENT)
    assert study.EVAL_SEED!=prior["plan"]["sensor_noise"]["seed"]
    assert study.EVAL_SEED not in (6101,7103,7109,7121,7127)
    assert prior["plan"]["sensor_noise"]["sigma_per_axis_m"]==study.prior.SIGMA_M
