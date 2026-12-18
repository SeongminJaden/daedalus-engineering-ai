"""Hold odd rings at fixed angular offsets around X before constrained axial take-up."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_chain_links import verify
from scripts.measure_chain_pull import shells, take_up


def twisted(parts, degrees):
    # The minimum ideal centreline distance stays at the two axial tips
    # while pitch >= radius * (1 + |sin(twist)|). Restrict the sweep to
    # +/-30 degrees, so the original disjoint tube bounds hold throughout.
    if not np.isfinite(degrees) or abs(degrees)>30:
        raise ValueError("Twist outside the verified interval")
    rotation = trimesh.transformations.rotation_matrix(np.deg2rad(degrees),[1,0,0])
    return [p.copy().apply_transform(rotation) if i%2 else p for i,p in enumerate(parts)]


def measure(path, reference):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=reference["sha256"]:
        raise ValueError("Changed assembly")
    parts = shells(path)
    proof = verify(parts,refine=True)
    bound = proof["minimum_gap_bound_mm"]
    # Original surface distances are pose-specific. Only the invariant
    # tube bound can be reused after twisting the odd links.
    limits = dict(sha256=digest,rows=[dict(gap_mm=bound)]*11)
    rows = []
    for angle in (-30,-15,0,15,30):
        result = take_up(twisted(parts,angle),limits)
        if angle==0 and not np.allclose(result["offsets_mm"],reference["offsets_mm"],atol=1e-7,rtol=0):
            raise ValueError("Original pose differs from the archived replay")
        rows.append(dict(degrees=angle,total_mm=result["total_mm"],offsets_mm=result["offsets_mm"]))
    return dict(sha256=digest,initial_lower_bound_mm=bound,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    data = Path("docs/physical_ai")
    ref = json.loads((data/"chain-web-613-takeup.json").read_text())
    report = dict(source=measure(data/"interlocked-chain-001.glb",ref["source"]))
    if args.export:
        report["export"] = measure(args.export,ref["export"])
    print(json.dumps(report,indent=2,allow_nan=False))
