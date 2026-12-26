import numpy as np

from scripts.compare_complex_bore_return import ROOT, SOURCE, compare, section_values


def test_missing_section_is_unknown():
    assert section_values(None,np.zeros(2),0.) is None


def test_identity_preserves_all_fixed_axis_decisions():
    result=compare((ROOT/SOURCE).read_bytes())
    assert not result["unresolved_nodes"]
    assert result["changed_decisions"]==0 and result["maximum_absolute_delta_um"]==0
    assert len(result["rows"])==36 and all(len(r["samples"])==17 for r in result["rows"])


def test_shift_and_missing_node_control():
    from scripts.compare_complex_bore_return import controls
    result=controls()
    assert result["unresolved_nodes"]==["bushing-0-1"]
    assert result["changed_decisions"]>0
    assert result["maximum_absolute_delta_um"]>4.9
    assert result["changed_samples"]
