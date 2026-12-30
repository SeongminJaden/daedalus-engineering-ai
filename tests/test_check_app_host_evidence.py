from scripts.check_app_host_evidence import REQUIRED, screen

NOW = "2026-12-25T20:30:00+09:00"


def fixture():
    evidence = {k:dict(verified=True,host_id="synthetic-host",reference="synthetic:"+k,
                       valid_from="2026-12-25T00:00:00+09:00",
                       valid_until="2026-12-26T00:00:00+09:00") for k in REQUIRED}
    return dict(schema="daedalus.app_host_evidence.v1", provider="azure", host_type="cloud_gpu",
                host_id="synthetic-host", evidence=evidence, hardware=dict(
                    os="ubuntu",os_version="24.04",arch="x86_64",physical_cpu_cores=12,cpu_threads=24,
                    ram_gib=64,exposed_vram_gib=16,workspace_bytes=10**12,
                    gpu_vendor="nvidia",driver_version="570.26",memory_overclock_disabled=True))


def test_passing_declarations_never_authorize():
    r = screen(fixture(), NOW)
    assert not r["blockers"] and r["status"] == "review_required"
    assert not r["provisioning_authorized"] and not r["evidence_authenticity_verified"]


def test_vcpu_and_fractional_vram_are_not_assumed():
    record = fixture()
    del record["hardware"]["physical_cpu_cores"]
    record["hardware"]["exposed_vram_gib"] = 8
    record["hardware"]["driver_version"] = "570.9"
    b = screen(record, NOW)["blockers"]
    assert {"below_or_unknown:physical_cpu_cores","below_or_unknown:exposed_vram_gib",
            "driver_below_minimum"} <= set(b)


def test_host_binding_expiry_and_provider():
    record = fixture()
    record["provider"] = "aws"
    record["evidence"]["host_approval"]["host_id"] = "other"
    record["evidence"]["billing"]["valid_until"] = NOW
    b = screen(record, NOW)["blockers"]
    assert {"provider_outside_shortlist","unverified:host_approval","expired:billing"} <= set(b)


def test_local_and_unknown_evidence_block():
    record = fixture()
    record["host_type"] = "local"
    record["evidence"].clear()
    b = screen(record, NOW)["blockers"]
    assert "cloud_gpu_required" in b and all("unverified:"+k in b for k in REQUIRED)


def test_guide_installation_and_rendering_prerequisites():
    record = fixture()
    del record["hardware"]["memory_overclock_disabled"]
    record["workflow"] = "3dgs"
    assert {"memory_overclock_disabled_unverified", "vulkan_unverified"} <= set(screen(record, NOW)["blockers"])
    record["hardware"].update(memory_overclock_disabled=True, vulkan_available=True)
    assert screen(record, NOW)["status"] == "review_required"


def test_lambda_remote_session_and_license_return():
    record = fixture()
    record.update(provider="lambda", workflow="3dgs")
    hw = record["hardware"]
    hw.update(cpu_threads=30, ram_gib=226, exposed_vram_gib=24, vulkan_available=True)
    del hw["physical_cpu_cores"]
    needed = ("remote_desktop", "license_return_plan", "remote_nvidia_vulkan")
    blockers = screen(record, NOW)["blockers"]
    assert "below_or_unknown:physical_cpu_cores" in blockers
    assert all("unverified:" + key in blockers for key in needed)
    hw["physical_cpu_cores"] = 15
    for key in needed:
        record["evidence"][key] = dict(record["evidence"]["billing"], reference="synthetic:" + key)
    assert screen(record, NOW)["status"] == "review_required"
    record["evidence"]["remote_nvidia_vulkan"]["host_id"] = "other"
    assert screen(record, NOW)["blockers"] == ["unverified:remote_nvidia_vulkan"]


def test_runpod_requires_container_licensing_and_remote_session():
    record = fixture()
    record["provider"] = "runpod"
    needed = ("container_license_runtime", "remote_desktop", "license_return_plan")
    assert screen(record, NOW)["blockers"] == ["unverified:" + key for key in needed]
    for key in needed:
        record["evidence"][key] = dict(record["evidence"]["billing"], reference="synthetic:" + key)
    assert screen(record, NOW)["status"] == "review_required"
    record["evidence"]["container_license_runtime"]["host_id"] = "previous-pod"
    assert screen(record, NOW)["blockers"] == ["unverified:container_license_runtime"]
