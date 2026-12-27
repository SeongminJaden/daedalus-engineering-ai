import io
import json
import zipfile

import pytest
from scripts import build_synthetic_camera_bundle as study


def changed(bundle, name, transform):
    with zipfile.ZipFile(io.BytesIO(bundle)) as z:
        files = {n: z.read(n) for n in z.namelist()}
    manifest = json.loads(files.pop("manifest.json"))
    files[name] = transform(files[name])
    manifest["files"][name] = study.digest(files[name])
    files["manifest.json"] = json.dumps(manifest, sort_keys=True, indent=2).encode() + b"\n"
    return study.encode_zip(files)


def test_deterministic_bundle_reprojects_all_points():
    a, b = study.build(), study.build()
    assert a == b
    result = study.validate(a)
    assert result["views"] == 2 and result["points"] == 378
    assert result["max_reprojection_error_px"] < 1e-8
    assert not result["vendor_compatibility_verified"]


def test_changed_pose_and_intrinsics_rejected_even_with_updated_hash():
    bundle = study.build()
    def pose(raw):
        rows = raw.decode().splitlines()
        fields = rows[0].split()
        fields[5] = str(float(fields[5]) + .01)
        rows[0] = " ".join(fields)
        return ("\n".join(rows) + "\n").encode()
    with pytest.raises(ValueError, match="reprojection"):
        study.validate(changed(bundle, "sparse/0/images.txt", pose))
    with pytest.raises(ValueError, match="intrinsics"):
        study.validate(changed(bundle, "sparse/0/cameras.txt", lambda b: b.replace(b"110.0", b"111.0")))
