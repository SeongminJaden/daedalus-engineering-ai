"""Locate quarter-pitch and extinction transitions on an integer speed grid."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.encoder_exposure import (ROOT, PARENT as BEAM, PITCH_UM, RADIUS, SLOTS,
                                      continuous_count, integrated, openings, transmission_cdf)

PARENT = "d73d8d93d4da8d5d70100339eca078a926a955b58ce212c98af7ed68299f2ab0"
TRAVEL_PER_RPM = 2*np.pi*RADIUS*1000/60*10e-6


def transitions(arcs):
    # The largest support must respect the same opaque-gap condition as the replay.
    integrated(arcs,120,6600*TRAVEL_PER_RPM)
    widths = np.diff(arcs,axis=1).ravel()*PITCH_UM
    if len(widths)!=SLOTS or widths.min()<=max(60,PITCH_UM/4):
        raise ValueError("Expected every slot to start above both thresholds")
    events = {}
    for first in range(1,6601,200):
        travel = np.arange(first,first+200)[:,None]*TRAVEL_PER_RPM
        for name,x in (("short_rpm",PITCH_UM/8),("missing_rpm",0.)):
            def cdf(z):
                return transmission_cdf(z,120,travel)
            below = cdf(x+widths/2)-cdf(x-widths/2)<.5
            for i in np.flatnonzero(below.any(axis=0)):
                row = events.setdefault(int(i),dict(period=int(i),width_um=float(widths[i])))
                row.setdefault(name,int(first+below[:,i].argmax()))
    return [events[i] for i in sorted(events)]


def study(export):
    files = {}
    for name,digest in (("exposure",PARENT),("beam",BEAM)):
        raw = (ROOT/f"encoder-web-615-{name}.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed optical archive")
        files[name] = json.loads(raw)
    results = {}
    for key,path in (("source",ROOT/"encoder-disk-001.glb"),("job_615",export)):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=files["beam"][key]["sha256"]:
            raise ValueError("Unexpected GLB")
        arcs = openings(trimesh.load_scene(path,process=False).to_mesh())
        events = transitions(arcs)
        speeds = {r["rpm"] for r in files["exposure"]["rows"] if r["beam_um"]==120}
        for event in events:
            for name in ("short_rpm","missing_rpm"):
                if name in event:
                    speeds.update((event[name]-1,event[name]))
        checks = []
        for rpm in sorted(speeds):
            visible,missing = integrated(arcs,120,rpm*TRAVEL_PER_RPM)
            count = continuous_count(visible)
            short = [r["period"] for r in events if r.get("short_rpm",6601)<=rpm]
            if (missing != [r["period"] for r in events if r.get("missing_rpm",6601)<=rpm]
                    or count != 4*(SLOTS-len(short))):
                raise ValueError("Threshold scan and edge order disagree")
            for old in files["exposure"]["rows"]:
                if old["scene"]==key and old["beam_um"]==120 and old["rpm"]==rpm:
                    if old["continuous_count"]!=count or old["missing_periods"]!=missing:
                        raise ValueError("Prior exposure control changed")
            checks.append(dict(rpm=rpm,continuous_count=count,missing=missing))
        results[key] = dict(events=events,checks=checks)
    return dict(schema="daedalus.encoder_speed_limits.v1",parent_sha256=PARENT,results=results,
                scope="First strictly sub-threshold integer rpm through 6600. Uniform 120 µm beam, "
                      "10 µs moving average. Short means width below one quarter pitch, including extinction.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
