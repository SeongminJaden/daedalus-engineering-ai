"""Profile local geometry review of the pinned synthetic label-roll source."""
import argparse
import hashlib
import json
import platform
import resource
import subprocess
import sys
import time

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build

TIMEOUT_S = 120


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def worker():
    from scripts.review_label_roll_projection import compare as projection
    from scripts.review_label_roll_surface_gap import compare as surface_gap

    source = build()
    if digest(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    results = {}
    for name, fn in (("projection", projection), ("surface_gap", surface_gap)):
        start = time.perf_counter()
        report = fn(source)
        elapsed = time.perf_counter() - start
        if report["status"] != "compared":
            raise ValueError("Incomplete local review: " + name)
        results[name] = dict(status=report["status"], elapsed_s=elapsed,
                             report_sha256=digest(json.dumps(report, sort_keys=True, allow_nan=False).encode()))
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        peak_bytes = peak
    elif sys.platform.startswith("linux"):
        peak_bytes = peak * 1024
    else:
        raise ValueError("Unknown peak RSS units")
    return dict(schema="daedalus.local_label_roll_profile.v1", source_sha256=SOURCE_SHA,
                source_bytes=len(source), reviews=results, process_peak_rss_bytes=peak_bytes,
                python=platform.python_version(), system=platform.system(),
                scope="One local CPU process, including imports and source construction. "
                      "RSS is process peak, not per-review memory. Timing is environment dependent. "
                      "No service, GPU, cloud cost or APP runtime measurement.")


def profile():
    result = subprocess.run([sys.executable, "-m", "scripts.profile_label_roll_review", "--worker"],
                            capture_output=True, text=True, check=True, timeout=TIMEOUT_S)
    return json.loads(result.stdout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    print(json.dumps(worker() if args.worker else profile(), indent=2, allow_nan=False))
