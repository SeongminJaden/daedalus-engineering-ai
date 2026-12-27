"""Profile the local high-detail WEB reviewer on bounded synthetic controls."""
import argparse
import json
import os
import platform
import resource
import subprocess
import sys
import time

from scripts.profile_app_workcell_preflight import rss_bytes

CASES = ("identity", "shifted")


def worker(case):
    if case not in CASES:
        raise ValueError("Unknown control")
    start, cpu = time.perf_counter(), time.process_time()
    from scripts.review_web_high_detail_receipt import control, SOURCE
    from scripts.check_complex_workcell_bore_resolution import ROOT

    result = control(case == "shifted")["review"]
    elapsed, cpu_elapsed = time.perf_counter() - start, time.process_time() - cpu
    return dict(case=case, source_sha256=result["source_sha256"],
                output_sha256=result["output_sha256"], source_bytes=(ROOT / SOURCE).stat().st_size,
                wall_seconds=elapsed, cpu_seconds=cpu_elapsed,
                process_peak_rss_bytes=rss_bytes(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                                                 sys.platform),
                changed_fit_decisions=result["bore"]["changed_decisions"],
                camera_status=result["camera"]["status"])


def run(case, timeout=60):
    if case not in CASES or type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("Invalid control or timeout")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    try:
        process = subprocess.run([sys.executable, "-m", "scripts.profile_web_high_detail_review",
                                  "--worker", case], capture_output=True, text=True,
                                 timeout=timeout, check=True, env=env)
    except subprocess.TimeoutExpired:
        return dict(case=case, status="timeout")
    except subprocess.CalledProcessError as exc:
        return dict(case=case, status="failed", exit_code=exc.returncode)
    result = json.loads(process.stdout)
    if result.get("case") != case:
        raise ValueError("Mismatched worker output")
    return dict(status="measured", **result)


def profile():
    return dict(schema="daedalus.web_high_detail_local_profile.v1",
                environment=dict(system=platform.system(), machine=platform.machine(),
                                 python=platform.python_version(), blas_threads=1),
                runs=[run(case) for case in CASES],
                scope="One isolated local CPU review per synthetic control. Wall and CPU times "
                      "include reviewer imports and source loading. Peak RSS covers the worker "
                      "process. No WEB service, GPU or credit cost is measured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", choices=CASES)
    args = parser.parse_args()
    print(json.dumps(worker(args.worker) if args.worker else profile(), indent=2, allow_nan=False))
