import json
from pathlib import Path

import pytest

from scripts.select_app_stress_controls import SCENARIOS, audit, choose


def test_selection_reproduces_and_respects_distinct_budgets():
    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-stress-selection-v1.json"
    assert result == json.loads(path.read_text())
    selected = {k: r["selected"] for k, r in result["decisions"].items()}
    assert selected == dict(loose="surface-128-512.glb", geometry="surface-768-512.glb",
                            texture="surface-128-4096.glb", combined="surface-768-4096.glb",
                            combined_limited=None)


def test_incomplete_and_nonfinite_candidates_do_not_pass():
    budget = SCENARIOS["loose"]
    assert choose({"missing": {}, "nan": dict(budget, height_rms_mm=float("nan"))}, budget)["selected"] is None
    with pytest.raises(ValueError):
        choose({}, dict(budget, height_rms_mm=float("nan")))
