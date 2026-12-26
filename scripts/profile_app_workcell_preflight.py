"""Measure local CPU preflight cost in isolated, bounded processes."""
import argparse
import json
import resource
import subprocess
import sys
import time

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.estimate_app_input_payload import inspect


def rss_bytes(value, platform):
    if platform == "darwin":
        return int(value)
    if platform.startswith("linux"):
        return int(value)*1024
    raise ValueError("Unsupported peak RSS units")


def worker(name):
    if name not in PINS:
        raise ValueError("Unknown pinned workcell")
    blob=(ROOT/name).read_bytes()
    case=dict(file=name,sha256=PINS[name],bytes=len(blob),
              triangles={"complex-workcell-001.glb":167370,"complex-workcell-002.glb":499146}[name])
    start=time.perf_counter()
    result=inspect(case,blob,include_limits=True)
    elapsed=time.perf_counter()-start
    peak=rss_bytes(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,sys.platform)
    return dict(file=name,sha256=result["sha256"],preflight_seconds=elapsed,
                process_peak_rss_bytes=peak,triangles=result["input_limits"]["triangles"])


def profile(repeats=2):
    if type(repeats) is not int or not 1<=repeats<=3:
        raise ValueError("Expected one to three repetitions")
    rows=[]
    for name in PINS:
        for trial in range(repeats):
            command=[sys.executable,"-m","scripts.profile_app_workcell_preflight","--worker",name]
            result=subprocess.run(command,capture_output=True,text=True,timeout=30,check=True)
            rows.append(dict(trial=trial+1,**json.loads(result.stdout)))
    return dict(schema="daedalus.app_workcell_local_profile.v1",runs=rows,
                scope="Local CPU preflight timing and process peak RSS, including interpreter and imports. "
                      "Machine-dependent observations, not APP runtime, GPU memory or cloud cost.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--worker",choices=tuple(PINS))
    p.add_argument("--repeats",type=int,default=2)
    args=p.parse_args()
    print(json.dumps(worker(args.worker) if args.worker else profile(args.repeats),indent=2,allow_nan=False))
