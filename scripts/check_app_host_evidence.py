"""Screen manually supplied cloud host evidence for AeroPyle APP eligibility."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re

from scripts.check_app_cloud_session_plan import timestamp

PROVIDERS = ("azure", "google_cloud", "nebius", "lambda", "runpod")
REQUIRED = ("host_approval", "desktop_license", "graphics_license", "hardware_inventory",
            "shutdown", "billing")


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"\d+(?:\.\d+){0,3}", value):
        raise ValueError("Invalid driver version")
    parts = tuple(map(int, value.split(".")))
    return parts + (0,) * (4-len(parts))


def required_evidence(record):
    required = REQUIRED
    if record.get("provider") == "runpod":
        required += ("container_license_runtime",)
    if record.get("provider") in ("lambda", "runpod"):
        required += ("remote_desktop", "license_return_plan")
        if record.get("workflow") == "3dgs":
            required += ("remote_nvidia_vulkan",)
    return required


def screen(record, as_of):
    now = timestamp(as_of)
    if record.get("schema") != "daedalus.app_host_evidence.v1":
        raise ValueError("Unsupported host evidence")
    blockers = []
    if record.get("provider") not in PROVIDERS:
        blockers.append("provider_outside_shortlist")
    if record.get("host_type") != "cloud_gpu":
        blockers.append("cloud_gpu_required")
    host = record.get("host_id")
    if not isinstance(host,str) or not host.strip():
        blockers.append("missing_host_id")
    evidence = record.get("evidence", {})
    for key in required_evidence(record):
        item = evidence.get(key, {})
        if (not isinstance(item,dict) or item.get("verified") is not True
                or not host or item.get("host_id") != host
                or not isinstance(item.get("reference"),str) or not item["reference"].strip()):
            blockers.append("unverified:" + key)
            continue
        try:
            start, end = timestamp(item["valid_from"]), timestamp(item["valid_until"])
            if not start <= now < end:
                blockers.append("expired:" + key)
        except (ValueError, TypeError, KeyError):
            blockers.append("invalid_time:" + key)
    hw = record.get("hardware", {})
    if hw.get("os") != "ubuntu" or hw.get("os_version") != "24.04" or hw.get("arch") != "x86_64":
        blockers.append("os_unverified_or_unsupported")
    for key, minimum in (("physical_cpu_cores",12), ("cpu_threads",24), ("ram_gib",64),
                         ("exposed_vram_gib",16), ("workspace_bytes",10**12)):
        value = hw.get(key)
        if type(value) is not int or value < minimum:
            blockers.append("below_or_unknown:" + key)
    if hw.get("gpu_vendor") != "nvidia":
        blockers.append("nvidia_gpu_unverified")
    if hw.get("memory_overclock_disabled") is not True:
        blockers.append("memory_overclock_disabled_unverified")
    workflow = record.get("workflow", "desktop_optimizer")
    if workflow not in ("desktop_optimizer", "3dgs"):
        blockers.append("unsupported_workflow")
    if workflow == "3dgs" and hw.get("vulkan_available") is not True:
        blockers.append("vulkan_unverified")
    try:
        if version(hw.get("driver_version")) < version("570.26"):
            blockers.append("driver_below_minimum")
    except ValueError:
        blockers.append("driver_unverified")
    return dict(schema="daedalus.app_host_screen.v1", status="blocked" if blockers else "review_required",
                blockers=blockers, provisioning_authorized=False, evidence_authenticity_verified=False,
                scope="Declarations only. Physical cores and exposed VRAM require host-specific evidence. "
                      "Passing does not establish license compatibility, live price or permission to launch.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, help="Private local host evidence JSON")
    p.add_argument("--as-of", required=True)
    args = p.parse_args()
    print(json.dumps(screen(json.loads(args.record.read_text()), args.as_of), indent=2))
