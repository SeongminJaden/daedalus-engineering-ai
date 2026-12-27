"""Bound and measure local source-screen costs for the rotating spool."""
import hashlib
import json
import platform
import resource
import subprocess
import sys
import time

from scripts import audit_selected_spool_rotation as audit
from scripts import select_label_roll_camera as selection

TIMEOUT_S = 120


def peak_bytes(value, platform_name):
    if platform_name == "darwin":
        return value
    if platform_name.startswith("linux"):
        return value * 1024
    raise ValueError("Unknown peak RSS units")


def worker():
    stages = {}
    for name, fn in (("camera_selection", selection.report), ("paired_discrimination", audit.report)):
        start = time.perf_counter()
        result = fn()
        elapsed = time.perf_counter() - start
        stages[name] = dict(elapsed_s=elapsed, report_sha256=hashlib.sha256(
            json.dumps(result, sort_keys=True, allow_nan=False).encode()).hexdigest())
    peak = peak_bytes(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, sys.platform)
    return dict(schema="daedalus.selected_spool_screen_profile.v1",
                source_sha256=result["source_sha256"], candidate_sha256=result["candidate_sha256"],
                selection_sha256=result["selection_sha256"], stages=stages,
                process_peak_rss_bytes=peak, python=platform.python_version(), system=platform.system(),
                scope="One local CPU process, including imports and source construction. "
                      "Peak RSS is cumulative. No GPU, APP runtime, service cost or credits measured.")


def profile():
    proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                          capture_output=True, text=True, check=True, timeout=TIMEOUT_S)
    return json.loads(proc.stdout)


if __name__ == "__main__":
    result = worker() if "--worker" in sys.argv else profile()
    print(json.dumps(result, indent=2, allow_nan=False))
