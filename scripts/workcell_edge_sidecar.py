"""Carry source edge centres as quantized corrections bound to a specific GLB pair."""
import json
from struct import Struct
from zlib import crc32

import numpy as np

from scripts.workcell_edge_reference import RINGS, inputs, observations, read

PARENT = "51800a833d81f688b6146315a14c04d6a1d8afdd64395485f2bb64e85449985d"
PACKET = Struct(">4sB32s32s8b")


def encode(delta_um, step_um, source_hash, export_hash):
    delta = np.asarray(delta_um, dtype=float)
    if delta.shape != (4,2) or not np.isfinite(delta).all() or type(step_um) is not int or not 1 <= step_um <= 255:
        raise ValueError("Expected four X/Z corrections and an integer micrometre step")
    values = np.rint(delta / step_um)
    ids = [bytes.fromhex(h) for h in (source_hash, export_hash)]
    if (values < -128).any() or (values > 127).any() or any(len(h)!=32 for h in ids):
        raise ValueError("Correction overflow or invalid asset identifier")
    data = PACKET.pack(b"DEC1", step_um, *ids, *values.astype(int).ravel())
    return data + crc32(data).to_bytes(4,'big')


def decode(data, source_hash, export_hash):
    if len(data) != PACKET.size+4 or crc32(data[:-4]) != int.from_bytes(data[-4:],'big'):
        raise ValueError("Incorrect packet size or checksum")
    magic, step, source, export, *values = PACKET.unpack(data[:-4])
    if magic != b"DEC1" or not step or (source.hex(),export.hex()) != (source_hash,export_hash):
        raise ValueError("Wrong version, scale or GLB pair")
    return np.reshape(values,(4,2))*step


def study():
    prior = json.loads(read("workcell-edge-reference-400.json",PARENT))
    rings = json.loads(read("workcell-ring-center-400.json",RINGS))
    digest,source,names,arms,export = inputs()
    ids = (digest,rings["export_sha256"])
    if digest != rings["source_sha256"] or prior["rings_sha256"] != RINGS:
        raise ValueError("Changed source or ring archive")
    native = np.array([r["source_bias_um"] for r in prior["rows"]])
    exported = np.array([r["export_bias_um"] for r in prior["rows"]])
    if not np.array_equal(export,exported[:,0]+1j*exported[:,1]):
        raise ValueError("Changed edge registration")
    margin = min(prior["minimum_source_decision_margin_um"].values())
    cases = []
    for step in (1,7,8,16,32):
        packet = encode(native-exported,step,*ids)
        corrected = exported+decode(packet,*ids)
        bound = float(step/np.sqrt(2))
        cases.append(dict(step_um=step,packet_hex=packet.hex(),rounding_bound_um=bound,
                          below_sampled_margin=bound<margin,corrected_xz_um=corrected.tolist(),
                          max_error_um=float(np.linalg.norm(corrected-native,axis=1).max()),
                          rigid=0,slip=0,contacts=0))
    for angle in range(0,360,15):
        shift = 17*complex(np.round(np.exp(1j*np.deg2rad(angle)),14))
        for tray,case,residual,hits in observations(4096,shift,source,names,arms,[0j]*4):
            for record in cases:
                accepted = abs(residual-complex(*record["corrected_xz_um"][tray])) <= prior["limit_um"]
                record[case] += int(accepted.sum())
                record["contacts"] += int(hits[accepted].sum())
    return dict(schema="daedalus.workcell_edge_sidecar.v1",parent_sha256=PARENT,
                source_sha256=ids[0],export_sha256=ids[1],packet_bytes=PACKET.size+4,
                minimum_decision_margin_um=margin,cases=cases,
                scope="Job 400 at 17 µm. Corrections apply only to four edge medians in tray order. "
                      "The rounding bound assumes exact export registration and unchanged sampled observations.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
