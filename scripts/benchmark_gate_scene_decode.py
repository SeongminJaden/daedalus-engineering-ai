"""Measure local CPU decoding of the pinned parent and synchronized gate scene."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import resource
import statistics
import subprocess
import sys
import tempfile
import time

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.review_workcell_gate_return import source_blob, SOURCE_SHA256, sha


def worker(path, expected):
    import numpy as np
    import trimesh
    from scripts.audit_app_input_limits import inspect_glb

    start = time.perf_counter()
    blob = Path(path).read_bytes()
    if hashlib.sha256(blob).hexdigest() != expected:
        raise ValueError("Changed benchmark source")
    declared = inspect_glb(blob)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    triangles = 0
    nodes = sorted(scene.graph.nodes_geometry)
    for name in nodes:
        transform, geometry = scene.graph[name]
        mesh = scene.geometry[geometry]
        v = trimesh.transform_points(mesh.vertices, transform)
        if not len(v) or not np.isfinite(v).all():
            raise ValueError("Invalid decoded vertices")
        low, high = np.minimum(low, v.min(axis=0)), np.maximum(high, v.max(axis=0))
        triangles += len(mesh.faces)
    if triangles != declared["triangles"] or not nodes:
        raise ValueError("Decoded triangle count mismatch")
    elapsed = time.perf_counter() - start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        peak = int(rss)
    elif sys.platform.startswith("linux"):
        peak = int(rss * 1024)
    else:
        raise ValueError("Unsupported RSS units")
    return dict(sha256=expected, bytes=len(blob), triangles=triangles, nodes=len(nodes),
                rest_bounds_m=[low.tolist(), high.tolist()], elapsed_seconds=elapsed,
                peak_process_rss_bytes=peak,
                environment=dict(system=platform.system(), machine=platform.machine(),
                                 python=platform.python_version(), trimesh=trimesh.__version__))


def measure(repeats=3, timeout=30):
    if type(repeats) is not int or not 1 <= repeats <= 5 or type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("Invalid repeat count or timeout")
    parent = (ROOT / "complex-workcell-002.glb").read_bytes()
    parent_sha = PINS["complex-workcell-002.glb"]
    gate = source_blob()
    if sha(parent) != parent_sha or sha(gate) != SOURCE_SHA256:
        raise ValueError("Changed source")
    from scripts.audit_app_input_limits import inspect_glb
    from scripts.estimate_app_input_payload import inspect as payload
    cases = {}
    for name, blob, digest in (("parent", parent, parent_sha), ("gate", gate, SOURCE_SHA256)):
        triangles = inspect_glb(blob)["triangles"]
        estimate = payload(dict(file=name, sha256=digest, bytes=len(blob), triangles=triangles), blob)
        cases[name] = dict(sha256=digest, payload_estimate=estimate, samples=[])
    with tempfile.TemporaryDirectory(prefix="gate-decode-") as temp:
        paths = {name: Path(temp) / (name + ".glb") for name in cases}
        paths["parent"].write_bytes(parent)
        paths["gate"].write_bytes(gate)
        for repeat in range(repeats):
            for name in (("parent", "gate") if repeat % 2 == 0 else ("gate", "parent")):
                case = cases[name]
                try:
                    process = subprocess.run([sys.executable, "-m", "scripts.benchmark_gate_scene_decode",
                                               "--worker", str(paths[name]), case["sha256"]], capture_output=True,
                                              text=True, check=True, timeout=timeout)
                    row = json.loads(process.stdout)
                    if row["sha256"] != case["sha256"]:
                        raise ValueError("Worker identity mismatch")
                    case["samples"].append(row)
                except subprocess.TimeoutExpired:
                    case["samples"].append(dict(status="timeout"))
                except (subprocess.CalledProcessError, ValueError, KeyError):
                    case["samples"].append(dict(status="worker_failed"))
    for case in cases.values():
        samples = case["samples"]
        complete = all("elapsed_seconds" in sample for sample in samples)
        case.update(status="measured" if complete else "unresolved",
                    median_seconds=statistics.median(s["elapsed_seconds"] for s in samples) if complete else None,
                    max_peak_rss_bytes=max(s["peak_process_rss_bytes"] for s in samples) if complete else None)
    return dict(schema="daedalus.gate_scene_decode.v1", cases=cases,
                scope="Local serial CPU decode, metadata and rest bounds. Time excludes imports and source generation. "
                      "Peak process RSS includes imports. No GPU, service runtime or cloud cost is measured.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--timeout", type=int, default=30)
    args = p.parse_args()
    print(json.dumps(worker(*args.worker) if args.worker else measure(args.repeats, args.timeout),
                     indent=2, allow_nan=False))
