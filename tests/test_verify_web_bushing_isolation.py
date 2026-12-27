import pytest

from scripts import verify_web_bushing_isolation as verify
from scripts import study_workcell_bore_section_control as bore
from scripts import study_workcell_material_patch_coverage as patch


@pytest.fixture(scope="module")
def fixture():
    material = verify.isolation.material
    source, _ = material.build()
    name = material.texture.bank.NAMES[0]
    points = material.binding(*material.parse(source), name)[0].reshape(-1, 3).astype(float)
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    candidate = patch.fault(bore.contract(source, name, center))
    def receipt(blob):
        return dict(schema="daedalus.workcell_bushing_receipt.v1", track="WEB", status="completed",
                    source_sha256=material.digest(source), output_sha256=material.digest(blob),
                    settings_sha256=material.digest(b"synthetic"), run_id="synthetic", build="synthetic")
    return source, candidate, name, receipt


@pytest.mark.parametrize("mechanism", ["bore_clearance", "material"])
def test_dual_fault_preserved_separately(fixture, mechanism):
    source, candidate, name, receipt = fixture
    result = verify.verify(receipt(candidate), source, candidate, name, mechanism)
    assert result["status"] == "local_witness_preserved" and result["findings"]
    assert result["measurements_preserved"]
    assert not result["isolated_service_reproduction_verified"]


def test_identity_has_no_supported_witness(fixture):
    source, _, name, receipt = fixture
    result = verify.verify(receipt(source), source, source, name, "bore_clearance")
    assert result["status"] == "no_supported_witness" and not result["findings"]
