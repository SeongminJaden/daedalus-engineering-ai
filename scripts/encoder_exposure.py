"""Continuous optical averaging during constant-speed encoder rotation."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.encoder_beam import PITCH_UM, RADIUS, SLOTS, detector, openings, phase_counts

ROOT = Path(__file__).resolve().parents[1]/"docs/physical_ai"
PARENT = "327c090d69daf36c7cb3af7715723a8df3a3f484895c57216630d81c7a5422d3"


def transmission_cdf(x, beam, travel):
    """CDF of the sum of two centred uniform offsets, in micrometres."""
    span = (beam+travel)/2
    y = np.clip(span-abs(x),0,span)
    narrow = np.minimum(beam,travel)
    tail = (y**2-np.maximum(y-narrow,0)**2)/(2*beam*travel)
    return np.where(x<0,tail,1-tail)


def integrated(arcs, beam, travel):
    if not np.isfinite([beam,travel]).all() or min(beam,travel)<0:
        raise ValueError("Expected nonnegative finite widths")
    if min(beam,travel)==0:
        return detector(arcs,beam+travel,.5)
    gaps = np.roll(arcs[:,0],-1)-arcs[:,1]
    gaps[-1] += SLOTS
    # If two openings contribute, the intervening opaque gap covers at least
    # half of this symmetric unimodal kernel, so the pair cannot trigger.
    if gaps.min()*PITCH_UM <= (beam+travel)/2:
        raise ValueError("Adjacent apertures require joint integration")
    half = (arcs[:,1]-arcs[:,0])*PITCH_UM/2
    def on(x):
        return transmission_cdf(x+half,beam,travel)-transmission_cdf(x-half,beam,travel) >= .5
    lo,hi = np.zeros_like(half),half+(beam+travel)/2
    keep = on(lo)
    for _ in range(48):
        mid = (lo+hi)/2
        high = on(mid)
        lo,hi = np.where(high,mid,lo),np.where(high,hi,mid)
    visible = arcs.mean(axis=1)[:,None]+lo[:,None]*[-1,1]/PITCH_UM
    return visible[keep],np.flatnonzero(~keep).tolist()


def continuous_count(arcs):
    """Evaluate each quadrature edge in angular order before clock sampling."""
    edges = np.sort(arcs.ravel()%SLOTS)
    times = np.concatenate((edges,(edges+.25)%SLOTS))
    order = np.argsort(times)
    if np.any(np.diff(times[order]) < 1e-10):
        raise ValueError("Ambiguous simultaneous edges")
    channels = np.arange(len(times)) >= len(edges)
    flags = channels[order]
    a = np.cumsum(~flags)%2
    b = np.cumsum(flags)%2
    # Resolve wraparound by evaluating both channels just before the first edge.
    a ^= np.searchsorted(arcs.ravel(),0.,side="left")%2
    b ^= np.searchsorted(arcs.ravel(),SLOTS-.25,side="left")%2
    return int(np.sum((a-np.roll(a,1))*(1-2*b)+(b-np.roll(b,1))*(2*a-1)))


def study(export):
    raw = (ROOT/"encoder-web-615-beam.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Beam archive changed")
    prior = json.loads(raw)
    rows = []
    for scene,path in (("source",ROOT/"encoder-disk-001.glb"),("job_615",export)):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=prior[scene]["sha256"]:
            raise ValueError("Wrong encoder file")
        arcs = openings(trimesh.load_scene(path,process=False).to_mesh())
        for rpm in (0,3000,4800,5400,6000,6600):
            travel = 2*np.pi*RADIUS*1000*rpm/60*10e-6
            for beam in (0,120):
                visible,missing = integrated(arcs,beam,travel)
                counts = {str(n):phase_counts(visible,n) for n in (32,128)}
                if not rpm and not beam and counts!=prior[scene]["cases"][0]["signed_counts"]:
                    raise ValueError("Point control mismatch")
                rows.append(dict(scene=scene,rpm=rpm,beam_um=beam,travel_um=travel,
                                 subquarter_pulses=int((np.diff(visible,axis=1)<.25).sum()),
                                 missing_periods=missing,continuous_count=continuous_count(visible),signed_counts=counts))
    return dict(schema="daedalus.encoder_exposure.v1",beam_archive_sha256=PARENT,rows=rows,
                scope="10 µs continuous moving average, 27.5 mm track, 50% threshold, 64 clock offsets. "
                      "Zero rpm denotes the instantaneous spatial control. Overlapping windows permitted.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
