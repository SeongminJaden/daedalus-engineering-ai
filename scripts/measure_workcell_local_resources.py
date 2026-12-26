"""Measure pinned workcell decoding and world bounds in isolated local processes."""
import argparse
import hashlib
import io
import json
import platform
import statistics
import subprocess
import sys
import time

from scripts.check_complex_workcell_bore_resolution import PINS, ROOT


def worker(name):
    import resource

    import numpy as np
    import trimesh
    from scripts.audit_app_input_limits import inspect_glb

    if name not in PINS:
        raise ValueError("Unknown workcell")
    start = time.perf_counter()
    blob = (ROOT / name).read_bytes()
    if hashlib.sha256(blob).hexdigest() != PINS[name]:
        raise ValueError("Workcell identity mismatch")
    declared = inspect_glb(blob)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    triangles = 0
    nodes = sorted(scene.graph.nodes_geometry)
    low, high = np.full(3, np.inf), np.full(3, -np.inf)
    for node in nodes:
        transform, geom = scene.graph[node]
        mesh = scene.geometry[geom]
        vertices = trimesh.transform_points(mesh.vertices, transform)
        if not len(vertices) or not np.isfinite(vertices).all():
            raise ValueError("Invalid world vertices")
        low = np.minimum(low, vertices.min(axis=0))
        high = np.maximum(high, vertices.max(axis=0))
        triangles += len(mesh.faces)
    if triangles != declared["triangles"] or not nodes:
        raise ValueError("Decoded triangle count differs from source")
    elapsed = time.perf_counter() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    if sys.platform == "darwin":
        peak_bytes = int(peak)
    elif sys.platform.startswith("linux"):
        peak_bytes = int(peak * 1024)
    else:
        raise ValueError("Unsupported peak RSS units")
    return dict(file=name, sha256=PINS[name], bytes=len(blob), triangles=triangles,
                geometry_nodes=len(nodes), bounds_m=[low.tolist(), high.tolist()],
                elapsed_seconds=elapsed, peak_process_rss_bytes=peak_bytes,
                environment=dict(system=platform.system(), machine=platform.machine(),
                                 python=platform.python_version(), trimesh=trimesh.__version__))


def measure(repeats=3, timeout=60):
    if type(repeats) is not int or not 1 <= repeats <= 5:
        raise ValueError("Repeats must be 1–5")
    if type(timeout) is not int or not 1 <= timeout <= 120:
        raise ValueError("Timeout must be 1–120 seconds")
    rows = []
    for name in PINS:
        samples = []
        for _ in range(repeats):
            try:
                run = subprocess.run([sys.executable, "-m", "scripts.measure_workcell_local_resources",
                                      "--worker", name], capture_output=True, text=True,
                                     check=True, timeout=timeout)
                sample = json.loads(run.stdout)
                if sample["file"] != name or sample["sha256"] != PINS[name]:
                    raise ValueError("Worker identity mismatch")
                samples.append(sample)
            except subprocess.TimeoutExpired:
                samples.append(dict(status="timeout"))
            except (subprocess.CalledProcessError, ValueError, KeyError):
                samples.append(dict(status="worker_failed"))
        complete = all("elapsed_seconds" in s for s in samples)
        rows.append(dict(file=name, sha256=PINS[name], samples=samples,
                         status="measured" if complete else "unresolved",
                         median_seconds=statistics.median(s["elapsed_seconds"] for s in samples) if complete else None,
                         max_peak_rss_bytes=max(s["peak_process_rss_bytes"] for s in samples) if complete else None))
    return dict(schema="daedalus.workcell_local_resources.v1", cases=rows,
                scope="Local serial CPU GLB identity, metadata, mesh decode and world bounds. "
                      "Elapsed excludes imports, process peak RSS includes imports. "
                      "Not AeroPyle runtime, GPU memory, cloud cost or output quality.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker", choices=PINS, help=argparse.SUPPRESS)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--timeout", type=int, default=60)
    args = p.parse_args()
    print(json.dumps(worker(args.worker) if args.worker else measure(args.repeats, args.timeout),
                     indent=2, allow_nan=False))
