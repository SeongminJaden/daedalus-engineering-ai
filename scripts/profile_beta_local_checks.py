"""Measure bounded local verification costs without running a beta service."""
import argparse
import json
import os
import platform
import resource
import subprocess
import sys
import time

CHECKS = ("web-target", "web-joint", "app-stress")


def worker(check):
    if check not in CHECKS:
        raise ValueError("Unknown local check")
    wall, cpu = time.perf_counter(), time.process_time()
    if check.startswith("web-"):
        from scripts.prepare_complex_workcell_motion import build
        source, _ = build()
        if check == "web-target":
            from scripts.audit_web_target_raster import compare
            result = compare(source)
        else:
            from scripts.audit_web_joint_visibility import audit
            result = audit(source)
        status, source_hash = result["status"], result["source_sha256"]
        source_bytes = len(source)
    else:
        from scripts.audit_app_stress_texture import reference
        from scripts.build_app_return_evidence import packet
        from scripts.select_app_return_tradeoff import select
        source = reference("surface-128-512.glb")
        result = packet("stress-base", source, 2, texture_registration=True,
                        surface_topology=True, resource_profile=True)
        choice = select([result], 120_000_000)
        status = "eligible" if choice["selected_sha256"] else "ineligible"
        source_hash = choice["source_sha256"]
        source_bytes = len(source)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # Darwin reports bytes, Linux reports KiB.
    if sys.platform not in ("darwin", "linux"):
        raise ValueError("Unsupported peak RSS units")
    return dict(check=check, status=status, source_sha256=source_hash, source_bytes=source_bytes,
                wall_seconds=time.perf_counter()-wall, cpu_seconds=time.process_time()-cpu,
                peak_rss_bytes=int(rss if sys.platform == "darwin" else rss*1024))


def run_check(check, timeout_seconds=45):
    if check not in CHECKS or not 1 <= timeout_seconds <= 120:
        raise ValueError("Invalid check or timeout")
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    try:
        proc = subprocess.run([sys.executable, "-m", __name__ if __name__ != "__main__"
                               else "scripts.profile_beta_local_checks", "--worker", check],
                              capture_output=True, text=True, timeout=timeout_seconds, env=env)
    except subprocess.TimeoutExpired:
        return dict(check=check, status="timeout", timeout_seconds=timeout_seconds)
    if proc.returncode:
        return dict(check=check, status="failed", exit_code=proc.returncode)
    try:
        result = json.loads(proc.stdout)
        if not isinstance(result, dict) or result.get("check") != check:
            raise ValueError("Wrong check")
        return result
    except (ValueError, TypeError):
        return dict(check=check, status="invalid_worker_output")


def profile():
    return dict(schema="daedalus.beta_local_profile.v1",
                environment=dict(system=platform.system(), machine=platform.machine(),
                                 python=platform.python_version(), blas_threads=1),
                checks=[run_check(check) for check in CHECKS],
                scope="One isolated local process per check, including imports and source loading. "
                      "Peak RSS is process high-water memory. No service, GPU or credit cost measured.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", choices=CHECKS)
    args = p.parse_args()
    print(json.dumps(worker(args.worker) if args.worker else profile(), indent=2, allow_nan=False))
