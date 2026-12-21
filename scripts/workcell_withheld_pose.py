"""Counterfactual insertions for the single withheld marker observation."""
import json
import numpy as np

from scripts.workcell_mark_gate import CENTRE, LIMIT, isolate, mismatch, observe, select
from scripts.workcell_sidecar_transfer import PARENT as PACKETS, REFERENCE, decode, inputs, read
from scripts.workcell_tray_threshold import native_gaps

PARENT = "1b2c62cff64ada06d91cc7d4c8e840401216c9a176e663cec504296f66b39bcb"


def study():
    data = json.loads(read("workcell-sidecar-transfer-400.json",PARENT))
    packets = json.loads(read("workcell-edge-sidecar-400.json",PACKETS))
    reference = json.loads(read("workcell-edge-reference-400.json",REFERENCE))
    digest, source, names, arms, export = inputs()
    if data["parent_sha256"] != PACKETS or packets["parent_sha256"] != REFERENCE:
        raise ValueError("Changed reference chain")
    packet, = [bytes.fromhex(c["packet_hex"]) for c in packets["cases"] if c["step_um"]==1]
    corrections = decode(packet,digest,packets["export_sha256"])
    refs = dict(source=[complex(*r["source_bias_um"]) for r in reference["rows"]],export=export,
                corrected=[b+complex(*c) for b,c in zip(export,corrections,strict=True)])
    (row,event), = [(r,e) for r in data["rows"] for e in r["withheld_before_registration"]]
    shift = row["shift_um"]*complex(np.round(np.exp(1j*np.deg2rad(event["angle_deg"])),14))
    phases,points = observe(row["width_px"],[shift]*4)
    index, = np.flatnonzero((phases==event["phase_px"]).all(axis=1))
    direct,recovered,centre,turn = select(points)
    if direct[index] or recovered[index]:
        raise ValueError("Expected withheld marker")
    sample = points[[index]]
    planar = np.stack([sample[:,:3].real,sample[:,:3].imag],axis=2)
    mask,centres,turns = isolate(sample)
    candidates = [("baseline",centre[index],turn[index])]
    for i in np.flatnonzero(mask[0]):
        candidates.append((f"omit_{i}",centres[0,i],turns[0,i]))
    rows = []
    for name,mid,rotation in candidates:
        for mode,motion in (("slip",0),("rigid",shift)):
            residual = mid-CENTRE-motion
            gaps = np.array([native_gaps(source,names,arms,t,np.array([residual]),np.array([rotation]))[0]
                             for t in range(4)])
            decisions = {}
            for key,offset in refs.items():
                distance = abs(residual-np.asarray(offset))
                accepted = distance<=reference["limit_um"]
                decisions[key] = dict(accepted_trays=np.flatnonzero(accepted).tolist(),
                                      contacts=int((gaps[accepted]<=0).sum()),distance_um=distance.tolist())
            rows.append(dict(candidate=name,mode=mode,unchecked_contacts=int((gaps<=0).sum()),
                             min_gap_um=float(gaps.min()),decisions=decisions))
    return dict(schema="daedalus.workcell_withheld_pose.v1",parent_sha256=PARENT,
                width_px=row["width_px"],shift_um=row["shift_um"],event=event,
                mismatch_um=float(mismatch(planar)[0]),limit_um=LIMIT,rows=rows,
                scope="Original decision withholds all four trays. Counterfactual commands on native bores "
                      "use the baseline or each viable three-marker fit. Marker order left, right, lower, upper.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
