from scripts.audit_web_screen_connectivity import compare
from scripts.prepare_web_occlusion_workcell import prepare


def test_source_identity_and_missing_screen():
    source, omitted = prepare()
    identity = compare(source)
    assert identity["status"] == "measured"
    assert not identity["missing_nodes"] and not identity["changed_nodes"]
    missing = compare(omitted)
    assert missing["missing_nodes"] == ["inspection-screen"]
    assert not missing["changed_nodes"]


def test_component_change_is_separate_from_triangle_reduction(monkeypatch):
    import scripts.audit_web_screen_connectivity as audit
    source = dict(components=1,boundary_edges=0,nonmanifold_edges=0,degenerate_triangles=0,triangles=10)
    monkeypatch.setattr(audit,"baseline",lambda:("a"*64,{"pin":source,"housing":source}))
    monkeypatch.setattr(audit,"inspect",lambda blob:{
        "pin":dict(source,components=2), "housing":dict(source,triangles=6)})
    result = audit.compare(b"synthetic")
    assert result["changed_nodes"]["pin"]["changed_fields"] == ["components"]
    assert "housing" not in result["changed_nodes"]
