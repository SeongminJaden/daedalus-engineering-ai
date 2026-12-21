import json
import numpy as np
import pytest
from scipy.optimize import linprog
from projects.manipulator import embodiment_behavior_clone_ambiguity as m


def test_four_reading_linear_program():
    data=m.study()
    assert data==json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-ambiguity-v1.json").read_text())
    source=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    archive=m.fb.dynamics.load(m.preflight.SIGNALS,source["signal_sha256"])
    cal=m.fb.dynamics.load(m.preflight.tare.access.SOURCE,source["calibration_sha256"])
    s=np.array([r["sensitivity_nm_per_kg"] for r in cal["holds"]])
    for row in archive["calibration_cases"]:
        wall=row["physical_wall_mm"]
        if wall==row["tare_wall_mm"]:
            continue
        case=data["cases"][str(wall)]
        # Variables: alternate mass, two free offsets, four reading perturbations, radius.
        y=(np.array(row["sensor_nm"])-row["tare_nm"]).flatten()
        design=np.column_stack([s.flatten(),np.tile(np.eye(2),(2,1)),-np.eye(4)])
        edge=np.column_stack([np.zeros((4,3)),np.eye(4)])
        lhs=np.column_stack([np.vstack([design,-design,edge,-edge]),-np.ones(16)])
        rhs=np.r_[y,-y,np.zeros(8)]
        bounds=[(0,None)]+[(None,None)]*6+[(0,None)]
        c=[0]*7+[1]
        optimum=linprog(c,A_ub=lhs,b_ub=rhs,bounds=bounds)
        assert optimum.success and optimum.fun==pytest.approx(case["minimum_bound_nm"],abs=1e-12)
        bounds[-1]=(0,case["smaller_bound_nm"])
        assert linprog(c,A_ub=lhs,b_ub=rhs,bounds=bounds).status==2
        assert case["at_bound"]["status"]=="ambiguous" and case["smaller_witness_selector"]["selected_wall_mm"]==wall


def test_nonnegative_mass_boundary():
    s=np.array([[0.,0.],[2.,4.]])
    threshold,mass,perturbation=m.certificate(-s,np.zeros_like(s),s)
    assert mass==0 and threshold==1 and np.max(abs(perturbation))==1
