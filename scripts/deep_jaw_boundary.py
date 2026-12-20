"""Resolve a one-edge gate transition without relying on solver tolerances."""
import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts import deep_jaw_gate as gate

PARENT = "dcbb41b911398ca0af897d31893dce8119631df68e324251f8aee415f6bd5810"


def bracket(value):
    point = np.float32(float(value))
    lo = point if Q(float(point)) < value else np.nextafter(point,np.float32(-np.inf))
    hi = point if Q(float(point)) >= value else np.nextafter(point,np.float32(np.inf))
    return float(lo),float(hi)


def shift(blob, boxes, target):
    mesh = gate.compare.decode(blob)
    a,b,c,d = boxes[0]
    vertices = mesh.vertices
    mask = (vertices[:,0]==b) & (vertices[:,2]>=c) & (vertices[:,2]<=d)
    if mask.sum()!=4:
        raise ValueError("Expected four patch edge vertices")
    vertices[mask,0] = target
    return mesh.export(file_type="glb",include_normals=False)


def study(directory):
    checked = gate.compare.model.checked
    root = gate.compare.ROOT
    source = json.loads(checked(root/"workcell-deep-jaw-gate-v1.json",PARENT))
    prior = json.loads(checked(root/"workcell-deep-jaw-asymmetric-v1.json",source["parent_sha256"]))
    rows = []
    for row,old in zip(source["results"],prior["results"],strict=True):
        if old["gate_edges_fraction"] != [.5,.5]:
            continue
        blob = checked(directory/row["file"],row["sha256"])
        width,boxes = gate.recover(blob)
        probe,length = width*.3,.0004
        slope = old["slope_um_per_mm"]*.001
        advance = Q(boxes[1][2])-Q(boxes[0][3])-Q(length)
        limit = Q(boxes[1][0])+Q(slope)*advance-Q(probe)
        lo,hi = bracket(limit)
        trials = []
        for edge in (boxes[0][1],float((limit+Q(boxes[0][1]))/2),lo,hi):
            data = shift(blob,boxes,edge)
            w,decoded = gate.recover(data)
            if w!=width or decoded != [[0.,float(np.float32(edge)),*boxes[0][2:]],boxes[1]]:
                raise ValueError("More than one edge changed")
            x = decoded[0][1]
            fixed = gate.clearance.verify(old["replanned"]["path_zx_m"],decoded,width,probe,length,slope)
            slack = limit-Q(x)
            witness = None
            if slack > 0:
                # Split spare lateral travel among both clearances and slope slack.
                start = float(Q(boxes[0][3])+Q(length)/2)
                end = float(Q(boxes[1][2])-Q(length)/2)
                right = float(Q(x)+slack/4)
                left = float(Q(boxes[1][0])-Q(probe)-slack/4)
                witness = [[-.003,right],[start,right],[end,left],[.003,left]]
                if not gate.clearance.verify(witness,decoded,width,probe,length,slope):
                    raise ValueError("Replanned path failed full segment check")
            trials.append(dict(sha256=sha256(data).hexdigest(),edge_m=x,
                               shift_nm=(x-boxes[0][1])*1e9,slack_nm=float(slack*10**9),
                               fixed_clear=fixed,replanned_path_zx_m=witness))
        rows.append(dict(width_um=old["width_um"],source_sha256=row["sha256"],
                         threshold_shift_nm=float((limit-Q(boxes[0][1]))*10**9),trials=trials))
    return dict(schema="daedalus.deep_jaw_boundary.v1",parent_sha256=PARENT,results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
