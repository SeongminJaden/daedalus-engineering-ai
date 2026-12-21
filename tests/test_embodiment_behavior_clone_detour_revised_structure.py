import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_revised_structure as model


def test_sources_stage_boundaries_peaks_and_holds():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-revised-structure-v1.json"
    study=json.loads(path.read_text())
    inputs={k:model.fb.dynamics.load(*s) for k,s in model.SOURCES.items()}
    for name,count in (("2mm",664),("3mm",768)):
        case=study["cases"][name]
        samples=case["samples"]
        assert len(samples)==count and case["trace_sha256"]==model.fb.bc._digest(samples)
        assert case["elapsed_s"]==inputs["destination"]["trials"][name]["elapsed_detour_s"]
        for k,stage in case["stages"].items():
            old=inputs[k]["trials" if k=="destination" else "cases"][name]
            positions=(old["motion"]["control_tick_q_rad"] if k in ("inbound","outbound")
                       else [r["q_rad"] for r in old["poses"]])
            start,end=stage["first_substep"], stage["end_substep_exclusive"]
            assert [x["q_rad"] for x in samples[start:end:4]]==positions[:-1]
            assert (samples[end] if end<count else case["final_state"])["q_rad"]==positions[-1]
        for metric,i in case["peak_substeps"].items():
            assert samples[i][metric]==max(r[metric] for r in samples)


def test_unchanged_outbound_against_prior_structural_history():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai"
    old=json.loads((path/"embodiment-behavior-clone-detour-response-v1.json").read_text())
    new=json.loads((path/"embodiment-behavior-clone-detour-revised-structure-v1.json").read_text())
    for name,row in new["cases"].items():
        for a,b in zip(row["samples"][:100],old["cases"][name]["outbound"]["samples"],strict=True):
            assert a["peak_stress_pa"]==b["effective"]["peak_stress_pa"]
            np.testing.assert_array_equal(a["tip_local_m"],b["effective"]["tip_local_m"])


def test_original_deadlines_and_exploratory_limits():
    root=Path(__file__).resolve().parents[1]/"docs/physical_ai"
    cases=json.loads((root/"embodiment-behavior-clone-detour-revised-structure-v1.json").read_text())["cases"]
    accepted=[]
    for name,row in cases.items():
        assert all(row["stages"][s]["commands"]<=72 for s in ("first_hold","destination"))
        assert row["forearm_mass_kg"]<=.3 and row["elapsed_s"]<=4.2
        assert max(s["tip_displacement_m"] for s in row["samples"])<=.65e-6
        if max(s["peak_stress_pa"] for s in row["samples"])<=150000:
            accepted.append(name)
    assert accepted==["3mm"]
