"""Bounded local cost comparison for the workcell position sidecar."""
import argparse
import hashlib
import json
import platform
import resource
import statistics
import sys
import time
import zlib

from scripts import pack_workcell_positions as packed
from scripts.prepare_animated_slide import parse


def benchmark(raw, repeats=3):
    if type(repeats) is not int or not 1 <= repeats <= 5:
        raise ValueError("Expected one to five repetitions")
    doc, binary = parse(raw)
    original = b"".join(packed.positions_view(doc, binary, i).tobytes()
                        for i in packed.indices(doc))
    compressed = zlib.compress(original, 6)
    if zlib.decompress(compressed) != original:
        raise ValueError("Lossless control failed")
    rows = []
    for bits in (12, 14):
        timings = {name: [] for name in ("pack", "restore", "deflate", "inflate")}
        hashes = set()
        sizes = set()
        for _ in range(repeats):
            start = time.perf_counter()
            sidecar = packed.pack(raw, bits)
            timings["pack"].append(time.perf_counter()-start)
            start = time.perf_counter()
            restored = packed.restore(raw, sidecar)
            timings["restore"].append(time.perf_counter()-start)
            start = time.perf_counter()
            zipped = zlib.compress(sidecar, 6)
            timings["deflate"].append(time.perf_counter()-start)
            start = time.perf_counter()
            decoded = zlib.decompress(zipped)
            timings["inflate"].append(time.perf_counter()-start)
            if decoded != sidecar:
                raise ValueError("Sidecar lossless control failed")
            hashes.add((hashlib.sha256(sidecar).hexdigest(), hashlib.sha256(restored).hexdigest()))
            sizes.add((len(sidecar), len(zipped)))
        if len(hashes) != 1 or len(sizes) != 1:
            raise ValueError("Nondeterministic output")
        sidecar_sha, restored_sha = hashes.pop()
        sidecar_bytes, zipped_bytes = sizes.pop()
        rows.append(dict(bits=bits, sidecar_bytes=sidecar_bytes, deflated_sidecar_bytes=zipped_bytes,
                         sidecar_sha256=sidecar_sha, restored_sha256=restored_sha,
                         median_seconds={k: statistics.median(v) for k,v in timings.items()}))
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return dict(schema="daedalus.position_storage_cost.v1", source_sha256=hashlib.sha256(raw).hexdigest(),
                repeats=repeats, python=platform.python_version(), system=platform.system(),
                process_peak_rss_bytes=peak if sys.platform=="darwin" else peak*1024,
                float32_position_bytes=len(original), lossless_zlib_position_bytes=len(compressed),
                cases=rows, scope="Local CPU wall times, including sidecar checksum. Peak RSS covers "
                "the entire process. Lossless zlib preserves source positions; packed cases are lossy. "
                "The sidecar requires the source GLB. No whole-file savings or service costs are measured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    print(json.dumps(benchmark(packed.source_bytes(packed.SOURCE), args.repeats), indent=2))
