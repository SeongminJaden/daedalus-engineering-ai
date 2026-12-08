import json
import zipfile

from scripts.audit_dataset_duplicates import audit_archives


def make_archive(path, source_id, source_sha, mesh_bytes, texture_bytes=b"same-texture"):
    manifest = {"source_id": source_id, "source_sha256": source_sha}
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("input.glb", mesh_bytes)
        archive.writestr("textures/albedo.png", texture_bytes)


def test_reports_repeated_source_and_mesh_across_archives(tmp_path):
    source_sha = "a" * 64
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"
    independent = tmp_path / "independent.zip"
    make_archive(first, "part-a", source_sha, b"same-mesh")
    make_archive(second, "part-a", source_sha, b"same-mesh")
    make_archive(independent, "part-b", "b" * 64, b"other-mesh", b"other-texture")

    report = audit_archives([first, second, independent])

    assert report["status"] == "duplicates_found"
    assert [item["value"] for item in report["duplicate_source_ids"]] == ["part-a"]
    assert [item["value"] for item in report["duplicate_source_sha256"]] == [source_sha]
    duplicate_assets = {item["value"]: item for item in report["duplicate_asset_sha256"]}
    assert set(duplicate_assets) == {
        "e9af82aa9deb1ec685466598bae8d2b83a567973d5805264fc13fd3d57057cff",
        "8f40e76bdf6d41172c32484200731ba49aed2c301d3f2789f696fb956e17ab95",
    }
    for group in duplicate_assets.values():
        assert {item["archive"] for item in group["occurrences"]} == {
            str(first.resolve()), str(second.resolve())
        }


def test_same_archive_reused_geometry_is_not_cross_archive_duplicate(tmp_path):
    archive_path = tmp_path / "single.zip"
    manifest = {"source_id": "part-a", "source_sha256": "a" * 64}
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("input.glb", b"same-mesh")
        archive.writestr("copy.glb", b"same-mesh")
        archive.writestr("textures/albedo.png", b"same-texture")

    report = audit_archives([archive_path])

    assert report["status"] == "unique"
    assert report["duplicate_source_ids"] == []
    assert report["duplicate_asset_sha256"] == []
