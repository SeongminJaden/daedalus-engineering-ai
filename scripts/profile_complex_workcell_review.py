"""Profile isolated local workcell review workers without running a service."""
import argparse
import hashlib
import json
import resource
import subprocess
import sys
import time

from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_camera_pair import source_bytes
from scripts.profile_app_workcell_preflight import rss_bytes
from scripts.review_complex_workcell_return import review
from scripts.screen_complex_bushing_quantization import quantize


def worker(name, bits):
    if name not in PINS or bits not in (0, 12):
        raise ValueError("Expected a registered source and identity or 12-bit control")
    raw = source_bytes(name)
    candidate = raw if bits == 0 else quantize(raw, bits)[0]
    start = time.perf_counter()
    result = review(name, candidate)
    elapsed = time.perf_counter() - start
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    peak = rss_bytes(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, sys.platform)
    return dict(source=name, bits_per_axis=bits or None, candidate_sha256=result["supplied_sha256"],
                review_sha256=hashlib.sha256(encoded).hexdigest(),
                review_seconds=elapsed, process_peak_rss_bytes=peak,
                changed_ellipse_signs=sum(r["changed_sign"] for r in result["ellipse"]["summaries"]),
                camera_status=result["camera"]["status"])


def profile():
    runs = []
    for name in PINS:
        for bits in (0, 12):
            command = [sys.executable, "-m", "scripts.profile_complex_workcell_review",
                       "--worker", name, str(bits)]
            result = subprocess.run(command, capture_output=True, text=True, timeout=90, check=True)
            runs.append(json.loads(result.stdout))
    return dict(schema="daedalus.complex_workcell_local_profile.v1", runs=runs,
                scope="Sequential local CPU review timings. Peak process RSS includes imports and "
                      "candidate preparation. No service, GPU memory or billing is measured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=2, metavar=("SOURCE", "BITS"))
    args = parser.parse_args()
    print(json.dumps(worker(args.worker[0], int(args.worker[1])) if args.worker else profile(),
                     indent=2, allow_nan=False))
