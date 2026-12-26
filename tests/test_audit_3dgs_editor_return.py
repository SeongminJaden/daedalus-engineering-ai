import struct

import pytest

from scripts import audit_3dgs_editor_return as audit
from scripts import prepare_web_3dgs_fixture as fixture


def test_registered_edit_and_wrong_region():
    expected = audit.audit(audit.deletion_control("guard"))
    assert expected["expected_guard_deletion_matches"]
    assert expected["missing_by_group"] == {"guard": 98, "plate": 0, "rail": 0}
    assert not audit.audit(fixture.encode())["expected_guard_deletion_matches"]
    assert not audit.audit(audit.deletion_control("rail"))["expected_guard_deletion_matches"]


def test_attribute_change_and_duplicate_are_detected():
    blob = audit.deletion_control("guard")
    header, body = blob.split(b"end_header\n", 1)
    changed = bytearray(body)
    struct.pack_into("<f", changed, fixture.PROPERTIES.index("opacity") * 4, -5.)
    result = audit.audit(header + b"end_header\n" + changed)
    assert result["changed_attribute_counts"] == {"opacity": 1}
    assert not result["expected_guard_deletion_matches"]
    width = len(fixture.PROPERTIES) * 4
    duplicate = header.replace(b"element vertex 280", b"element vertex 281") + b"end_header\n" + body + body[:width]
    assert audit.audit(duplicate)["duplicate_matches"] == 1


def test_ascii_reordering_and_invalid_input():
    blob = audit.deletion_control("guard")
    header, body = blob.split(b"end_header\n", 1)
    width = len(fixture.PROPERTIES) * 4
    rows = [struct.unpack_from("<" + "f" * len(fixture.PROPERTIES), body, i)
            for i in range(0, len(body), width)]
    ascii_body = "\n".join(" ".join(map(str, row)) for row in reversed(rows)).encode()
    ascii_blob = header.replace(b"binary_little_endian", b"ascii") + b"end_header\n" + ascii_body
    assert audit.audit(ascii_blob)["expected_guard_deletion_matches"]
    with pytest.raises(ValueError, match="length"):
        audit.parse_ply(blob[:-1])
