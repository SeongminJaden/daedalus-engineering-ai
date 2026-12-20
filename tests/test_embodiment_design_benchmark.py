import json
import pytest
from projects.manipulator import embodiment_design_benchmark as s


def sources():
    return [s.ref.frozen(name,sha) for name,sha in (
        ("embodiment-fixture-section-wall-tradeoff-v1.json",s.TRADE_SHA),
        ("embodiment-fixture-section-wall-four-high-v1.json",s.FINAL_SHA))]


def test_pairing_stable_and_missing_or_reserved_inputs_rejected():
    t,f=sources()
    rows=s.pack(t,f)[1]
    assert len({r["record_id"] for r in rows})==48
    assert len({r["condition_id"] for r in rows})==12
    for d in t["designs"]:
        d["cases"].reverse()
    t["designs"].reverse()
    assert s.pack(t,f)[1]==rows
    with pytest.raises(ValueError,match="development"):
        s.pack(dict(t,split="held_out"),f)
    f["recovered_station02_cases"]["3"].pop()
    with pytest.raises(ValueError,match="Missing"):
        s.pack(t,f)


def test_reproduction_and_independent_enumeration():
    d=s.study()
    assert d==json.loads((s.ref.ROOT/"embodiment-design-benchmark-v1.json").read_bytes())
    assert len(d["scenarios"])==8
    for sc in d["scenarios"]:
        for mode in [sc["joint"],*sc["fixed_baselines"]]:
            eligible={}
            for arm in d["designs"]:
                if "fixed_input" in mode and arm[mode["fixed_input"]]!=mode["fixed_value"]:
                    continue
                if arm["forearm_mass_kg"]>sc["mass_cap_kg"] or arm["nominal_stiffness_nm_rad"]>sc["nominal_stiffness_cap_nm_rad"]:
                    continue
                rows=[r for r in d["records"] if r["design_id"]==arm["design_id"]]
                if all(r["status"]=="verified" for r in rows):
                    eligible[arm["design_id"]]=max(r["transfer_rms_m"] for r in rows)
            assert mode["selected"]==[k for k,v in eligible.items() if v==min(eligible.values())]
            if not eligible:
                assert mode["status"]=="infeasible" and mode["worst_rms_m"] is None
            if "fixed_input" in mode and eligible:
                assert mode["excess_worst_rms_m"]==min(eligible.values())-sc["joint"]["worst_rms_m"]
