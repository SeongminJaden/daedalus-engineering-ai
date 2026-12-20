"""Compare nominal root bending at the same heavy-arm states as the tool displacement."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from .embodiment_fixture_stress import corners
from .embodiment_fixture_section_ramp_matrix import SUPPORT, RAMP_SHA, ref, run_case


def matched_point(state,link,moment,static,coef,*,support=SUPPORT):
    bend = corners(link,(0.,0.,0.),moment)
    corner = max(bend,key=lambda point: abs(bend[point]))
    vector = static+coef/support
    return dict(tick=state["tick"], time_s=state["time_s"],moment_local_nm=moment.tolist(),
                corner_yz_sign=corner,bending_pa=bend[corner], tool_vector_local_m=vector.tolist(),
                displacement_m=float(np.linalg.norm(vector)))


def measure(updates):
    peaks = {}
    count = 0
    def capture(*args):
        nonlocal count
        row=matched_point(*args)
        if row["tick"]!=count:
            raise ValueError("Noncontiguous stress samples")
        count+=1
        for key in ("bending_pa","displacement_m"):
            if key not in peaks or abs(row[key])>abs(peaks[key][key]):
                peaks[key]=row
    run=run_case(updates,observe=capture)
    label="immediate" if updates==1 else "ramp"
    frozen=ref.frozen("embodiment-fixture-section-ramp-v1.json",RAMP_SHA)
    if run!=frozen[label] or count!=768:
        raise ValueError("Replay diverged from frozen trajectory outcomes")
    return dict(schedule=label,peaks=peaks,sample_count=count,prefix_sha256=run["prefix_sha256"],
                full_rigid_and_structural_summary_verified=True)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(measure,(1,4)))
    return dict(schema="daedalus.fixture_section_ramp_stress.v1",source_sha256=RAMP_SHA,
                support_nm_rad=SUPPORT,task_id="panel_rows-01",velocity_phase=.5,cases=cases,
                scope="Simultaneous biaxial normal bending stress at outer corners of the nominal tube. "
                      "Axial and shear stresses excluded. The rigid prescribed-response loads do not vary "
                      "with support compliance. 192 Hz equivalent-static samples, no strength or fatigue verdict.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
