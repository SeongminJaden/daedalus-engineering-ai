"""Compare continuous edge order and one-sample spacing at 6000 rpm."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.encoder_exposure import ROOT, PITCH_UM, SLOTS, continuous_count, integrated, openings, phase_counts, transmission_cdf
from scripts.encoder_speed_limits import BEAM, TRAVEL_PER_RPM

PARENT = "a6d164e279ee8b53c336bc424bf9b36be81134c38e30098b39f7687e0e8ef8da"
SAMPLE_NS = 1e9/(100*SLOTS*128)
TRAVEL_UM_US = TRAVEL_PER_RPM*6000/10


def closest_pair(visible):
    edges = np.sort(np.concatenate((visible.ravel(),visible.ravel()+.25))%SLOTS)
    gaps = np.diff(edges,append=edges[0]+SLOTS)
    i = np.argmin(gaps)
    # Centre one clock interval on this pair to expose an offsets-grid miss.
    offset = ((edges[i]+gaps[i]/2)*128+.5)%1
    return float(gaps[i]*128*SAMPLE_NS), float(offset)


def scan(arcs):
    integrated(arcs,120,10*TRAVEL_UM_US)
    widths = np.diff(arcs,axis=1).ravel()
    gaps = np.roll(arcs[:,0],-1)-arcs[:,1]
    gaps[-1] += SLOTS
    # A beam with a symmetric kernel cannot extend an isolated half-power
    # pulse beyond its geometric opening. Protect edges of neighbouring slots.
    if len(arcs)!=SLOTS or min(widths.min(),gaps.min())<=.25+1/128:
        raise ValueError("Insufficient initial edge separation")
    travel = np.arange(1,1001)*TRAVEL_UM_US/100
    half = widths.min()*PITCH_UM/2
    limits = {}
    for label,x in (("order",.25),("spacing",.25+1/128)):
        centre = x*PITCH_UM/2
        power = transmission_cdf(centre+half,120,travel)-transmission_cdf(centre-half,120,travel)
        failed = np.flatnonzero(power<=.5)
        limits[label] = int(failed[0]+1) if len(failed) else None
    times = {0,300,400,500,1000}
    for tick in limits.values():
        if tick is not None:
            times.update([tick-1,tick])
    checks = []
    for tick in sorted(times):
        visible,missing = integrated(arcs,120,TRAVEL_UM_US*tick/100)
        count = continuous_count(visible)
        gap, offset = closest_pair(visible)
        counts = phase_counts(visible,128)
        if gap>SAMPLE_NS and counts!={str(count):64}:
            raise ValueError("Clock and angular counts disagree despite separated edges")
        checks.append(dict(exposure_us=tick/100, missing=len(missing), continuous=count,
                           pair_offset=offset,pair_count=int(next(iter(phase_counts(visible,128,offsets=[offset])))),
                           min_separation_ns=gap, margin_ns=gap-SAMPLE_NS, signed_counts=counts))
    return dict(first_failure_us={k:None if v is None else v/100 for k,v in limits.items()},checks=checks)


def study(export):
    def archive(name,digest):
        data = (ROOT/f"encoder-web-615-{name}.json").read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError("Changed archive")
        return json.loads(data)
    prior = archive("speed",PARENT)
    beam = archive("beam",BEAM)
    results = {}
    for key,path in (("source",ROOT/"encoder-disk-001.glb"),("job_615",export)):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=beam[key]["sha256"]:
            raise ValueError("Unexpected encoder")
        results[key] = scan(openings(trimesh.load_scene(path,process=False).to_mesh()))
        previous, = [r for r in prior["results"][key]["checks"] if r["rpm"]==6000]
        if results[key]["checks"][-1]["continuous"]!=previous["continuous_count"]:
            raise ValueError("Original exposure changed")
    return dict(schema="daedalus.encoder_clock_margin.v1",parent_sha256=PARENT,sample_ns=SAMPLE_NS,
                results=results,scope="6000 rpm, 120 µm beam, half power, 128 samples per pitch. "
                "Exposure grid 0.01 to 10 µs. Overlapping integration windows. No jitter.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
