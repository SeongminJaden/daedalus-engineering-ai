"""Measure isolated local APP source decoding, without starting the desktop app."""
import argparse
import hashlib
import json
import subprocess
import sys
import time

from scripts.benchmark_app_stress_sources import CASES


def worker(name):
    import resource
    from scripts.audit_app_stress_texture import reference, surface
    from scripts.audit_app_input_limits import check
    from scripts.plan_app_input_controls import read_pinned

    if name not in CASES:
        raise ValueError("Unknown stress source")
    start = time.perf_counter()
    blob = reference(name)
    row = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == name)
    counts = check(row, blob, "stress")
    mesh, uv, image = surface(blob)
    # Force image decode and a read of the materialized pixel data.
    image.load()
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        peak_bytes = int(peak)
    elif sys.platform.startswith("linux"):
        peak_bytes = int(peak * 1024)
    else:
        raise ValueError("Unsupported peak RSS units")
    return dict(file=name, sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                triangles=counts["triangles"], vertices=len(mesh.vertices), uv_vertices=len(uv),
                texture_dimensions=list(image.size), peak_process_rss_bytes=peak_bytes,
                elapsed_seconds=time.perf_counter()-start)


def measure(timeout=120):
    if type(timeout) is not int or not 1 <= timeout <= 600:
        raise ValueError("Timeout must be 1–600 seconds per source")
    rows = []
    for name in CASES:
        try:
            run = subprocess.run([sys.executable, "-m", "scripts.measure_app_source_resources", "--worker", name],
                                 capture_output=True, text=True, check=True, timeout=timeout)
            rows.append(json.loads(run.stdout))
        except subprocess.TimeoutExpired:
            rows.append(dict(file=name, status="timeout"))
        except (subprocess.CalledProcessError, json.JSONDecodeError):
            rows.append(dict(file=name, status="worker_failed"))
    return dict(schema="daedalus.app_local_source_resources.v1", cases=rows,
                scope="Local Python process peak RSS includes imports and source decoding. "
                      "Elapsed time excludes imports. Not AeroPyle runtime, GPU memory, or cloud cost.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", choices=CASES, help=argparse.SUPPRESS)
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()
    print(json.dumps(worker(args.worker) if args.worker else measure(args.timeout), indent=2, allow_nan=False))
