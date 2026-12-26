"""Compare registered GLB animation tracks with pygltflib's binary reader."""
import json
import struct
import warnings

import numpy as np
from pygltflib import GLTF2, __version__
from pygltflib.validator import validate

from scripts.audit_packed_workcell_layout import audit, digest
from scripts.prepare_complex_workcell_motion import build
from scripts.pack_workcell_bushing_positions import pack

SAMPLES = (0., .125, .25, .375, .5, .625, .75, .875, 1.)


def tracks(blob):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        gltf = GLTF2.load_from_bytes(blob)
        errors = validate(gltf, warning=True)
    if errors:
        raise ValueError("Local glTF validator rejected the document")
    binary = gltf.binary_blob()

    def read(index, kind, width):
        a = gltf.accessors[index]
        view = gltf.bufferViews[a.bufferView]
        if (a.type != kind or a.componentType != 5126 or a.sparse or a.normalized
                or view.buffer != 0 or view.byteStride or a.count < 2):
            raise ValueError("Unsupported animation accessor")
        offset = (view.byteOffset or 0) + (a.byteOffset or 0)
        size = a.count * width * 4
        if offset % 4 or (a.byteOffset or 0) + size > view.byteLength or offset + size > len(binary):
            raise ValueError("Invalid animation range")
        values = np.array(struct.unpack_from("<" + "f" * (a.count * width), binary, offset)).reshape(-1, width)
        if not np.isfinite(values).all():
            raise ValueError("Nonfinite animation")
        return values

    if len(gltf.animations or []) != 1:
        raise ValueError("Expected one animation")
    clip = gltf.animations[0]
    out = {}
    for channel in clip.channels:
        sampler = clip.samplers[channel.sampler]
        if channel.target.path != "translation" or sampler.interpolation != "LINEAR":
            raise ValueError("Unsupported animation channel")
        name = gltf.nodes[channel.target.node].name
        t = read(sampler.input, "SCALAR", 1)[:, 0]
        xyz = read(sampler.output, "VEC3", 3)
        if name in out or len(t) != len(xyz) or np.any(np.diff(t) <= 0) or t[0] != 0 or t[-1] != 1:
            raise ValueError("Invalid keyframes")
        out[name] = dict(times=t, xyz=xyz)
    if len(out) != 2:
        raise ValueError("Expected two animated nodes")
    return out


def compare(source, candidate):
    audit(source, candidate)
    a, b = tracks(source), tracks(candidate)
    if set(a) != set(b):
        raise ValueError("Animated targets changed")
    rows = []
    for name in sorted(a):
        x, y = a[name], b[name]
        if not np.array_equal(x["times"], y["times"]) or not np.array_equal(x["xyz"], y["xyz"]):
            raise ValueError("Animation keyframes changed")
        def sample(track, t):
            return np.array([np.interp(t, track["times"], track["xyz"][:, i]) for i in range(3)])
        errors = [float(np.linalg.norm(sample(x, t) - sample(y, t))) for t in SAMPLES]
        travel = float(np.ptp(x["xyz"], axis=0).max())
        if travel <= 0:
            raise ValueError("Frozen animation")
        rows.append(dict(node=name, keyframes=len(x["times"]), travel_m=travel, max_sample_error_m=max(errors)))
    return dict(schema="daedalus.packed_workcell_animation.v1", source_sha256=digest(source),
                candidate_sha256=digest(candidate), decoder_version=__version__, sample_times_s=list(SAMPLES),
                rows=rows, scope="Local glTF accessor and translation interpolation check. "
                                 "Rendering, service compatibility and playback remain unverified.")


if __name__ == "__main__":
    source, _ = build()
    candidate, _ = pack(source)
    print(json.dumps(compare(source, candidate), indent=2, allow_nan=False))
