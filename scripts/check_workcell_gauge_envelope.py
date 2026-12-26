"""Bound swept gauge surface encounters without assuming a solid obstruction."""
import hashlib
import json

import numpy as np

from scripts.check_workcell_gauge_entry import (
    ROOT, SOURCE, first_intrusion, load, mesh_at, quantize, source_bytes,
)

ENTRY = ("complex-workcell-gauge-entry-v1.json",
         "f4736382dafdc7729a051623cbb4007da6e33f6006cfdbc18025f88e19b41b3a")


def surface_envelope(triangles, origin, axis, radius, start):
    """Return first and last surface encounters; the span may contain gaps."""
    axis, origin = np.asarray(axis, float), np.asarray(origin, float)
    first = first_intrusion(triangles, origin, axis, radius, start)
    if first["status"] == "no_surface_intrusion":
        return dict(status="no_surface_intrusion", first_m=None, last_m=None,
                    span_m=None, last_witness_m=None, last_face_index=None)
    reverse_start = float(((np.asarray(triangles)-origin) @ axis).min())-.001
    last = first_intrusion(triangles, origin, -axis, radius, reverse_start)
    if last["status"] != "surface_intrusion":
        raise ValueError("Inconsistent reverse surface query")
    last_m = -((np.asarray(last["witness_m"])-origin) @ axis)-start
    if last_m < first["depth_m"]-1e-12:
        raise ValueError("Reversed encounter envelope")
    return dict(status="surface_encounter_envelope", first_m=first["depth_m"],
                last_m=float(last_m), span_m=float(last_m-first["depth_m"]),
                last_witness_m=last["witness_m"], last_face_index=last["face_index"])


def audit():
    raw_entry = (ROOT/ENTRY[0]).read_bytes()
    if hashlib.sha256(raw_entry).hexdigest() != ENTRY[1]:
        raise ValueError("Changed entry receipt")
    entry = json.loads(raw_entry)
    raw = source_bytes(SOURCE)
    blobs = {"source": raw, **{str(b): quantize(raw, b)[0] for b in (12, 14)}}
    hashes = {k: hashlib.sha256(v).hexdigest() for k, v in blobs.items()}
    if hashes != entry["hashes"]:
        raise ValueError("Changed source or quantized control")
    results = {}
    for key, blob in blobs.items():
        mesh = mesh_at(load(blob), entry["node"])
        if mesh is None:
            raise ValueError("Missing selected bushing")
        result = surface_envelope(mesh.triangles, entry["origin_m"], entry["axis"],
                                  entry["radius_m"], entry["start_coordinate_m"])
        old = entry["results"][key]
        if result["first_m"] != old["depth_m"]:
            raise ValueError("Entry receipt mismatch")
        results[key] = result
    return dict(schema="daedalus.workcell_gauge_envelope.v1", entry_sha256=ENTRY[1],
                node=entry["node"], hashes=hashes, results=results,
                scope="Axial range of surface encounters for the registered swept cylinder. "
                "The envelope may contain gaps and does not measure force, volume or service output.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
