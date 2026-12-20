from hashlib import sha256
from io import BytesIO
import json
import subprocess
import sys
from zipfile import ZipFile

from scripts.separator_evidence import DATA, package


def test_bundle_contents_and_integrity(tmp_path):
    raw = (DATA/"separator-evidence-v1.zip").read_bytes()
    with ZipFile(BytesIO(raw)) as archive, ZipFile(BytesIO(package())) as rebuilt:
        assert archive.namelist() == rebuilt.namelist()
        assert [p.split("/")[-1] for p in archive.namelist() if p.endswith(".glb")] == [
            "complex-workcell-001.glb","jacket-separator-001.glb"]
        for path in archive.namelist():
            assert archive.read(path) == rebuilt.read(path)
        checks = archive.read("SHA256SUMS").decode().splitlines()
        assert len(checks) == len(archive.namelist())-1
        for line in checks:
            digest,name = line.split("  ",1)
            assert sha256(archive.read(name)).hexdigest() == digest
        archive.extractall(tmp_path)
    command = [sys.executable,"-m","scripts.separator_evidence"]
    result = json.loads(subprocess.check_output(command,cwd=tmp_path,timeout=90))
    assert result["input_kind"] == "source_control"
    assert result["measured"]["gap12_at_one_px2"] == [524,3120]
    assert result["archived_web_400"]["gap12_alerts"] == [3120,2040]
    (tmp_path/"README.md").write_text("changed")
    failure = subprocess.run(command,cwd=tmp_path,capture_output=True,timeout=20)
    assert failure.returncode and b"Changed evidence file README.md" in failure.stderr
