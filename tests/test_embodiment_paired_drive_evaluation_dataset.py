import hashlib

import pytest

from projects.manipulator import embodiment_paired_drive_evaluation_dataset as study


def test_selection_input_has_no_holdout_reads(monkeypatch):
    original=study.pinned
    def only_development(ref):
        assert ref==study.DEV
        return original(ref)
    monkeypatch.setattr(study,"pinned",only_development)
    table=study.decision_inputs()
    assert set(table["families"])=={"faceplate","tooling_balls","gasket","focus_ladder"}
    assert len(table["decisions"])==5 and "episodes" not in table


def test_roundtrip_coverage_and_outcome_labels(tmp_path):
    doc=study.export()
    raw=study.io.prior.encoded(doc).encode()
    path=tmp_path/"paired.json"
    path.write_bytes(raw)
    assert hashlib.sha256(raw).hexdigest()=="d5bd163382746cec5632d642919f5c6989dea4d6d3cc25168493ad5e1d47e2cf"
    ev=study.read(path,"evaluation")
    assert ev["unique_executions"]==len({m["execution_key"] for m in ev["marks"].values()})==8
    assert len(ev["episodes"])==8 and len(ev["marks"])==8
    for e in ev["episodes"]:
        if e["candidate"].endswith("/frozen"):
            assert e["status"]=="unassessed" and e["mark_ids"] is None
        else:
            rows=[ev["marks"][i] for i in e["mark_ids"]]
            assert [r["ordinal"] for r in rows]==[1,2]
            assert all(r["episode_id"]==e["id"] for r in rows)
    decision=next(x for x in doc["selection"]["decisions"] if x["context"]=="lower_torque")
    chosen=decision["chosen_candidate"]
    scores=ev["decision_scores"][decision["id"]]["candidate_scores"][chosen]["families"]
    for e in ev["episodes"]:
        if e["candidate"]==chosen:
            highest=max(ev["marks"][i]["peak_requested_nm"] for i in e["mark_ids"])
            assert (highest<=decision["budgets"]["requested_torque_nm"])==(scores[e["family"]]["status"]=="eligible")


def test_reader_rejects_imputed_episode(tmp_path):
    doc=study.export()
    absent=next(e for e in doc["evaluation"]["episodes"] if e["mark_ids"] is None)
    observed=next(e for e in doc["evaluation"]["episodes"] if e["mark_ids"])
    absent.update(status="observed",mark_ids=observed["mark_ids"])
    path=tmp_path/"spliced.json"
    path.write_text(study.io.prior.encoded(doc))
    with pytest.raises(ValueError,match="authenticated"):
        study.read(path,"all")
