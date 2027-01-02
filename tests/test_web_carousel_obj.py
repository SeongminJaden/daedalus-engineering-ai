from zipfile import ZipFile

import pytest

from scripts.check_web_carousel_obj import check
from scripts.web_dielectric_carousel import build


@pytest.mark.parametrize('low,extra,expected', [
    ('Ni 1.33', '', True),
    ('', '', False),
    ('Ni 2', '', False),
    ('Ni 1.33', 'usemtl C\nf 1 2 3', False),
    ('Ni 1.33\nNi 1.33', '', False),
])
def test_face_bindings(tmp_path, low, extra, expected):
    source = tmp_path / 'carousel.glb'
    source.write_bytes(build())
    delivery = tmp_path / 'output.zip'
    with ZipFile(delivery, 'w') as archive:
        archive.writestr('model.obj', f"""mtllib coat.mtl
v 0 0 0
v 1 0 0
v 0 1 0
o low
usemtl A
f 1 2 3
{extra}
o reference
usemtl B
f 1 2 3
o high
usemtl C
f 1 2 3
""")
        archive.writestr('coat.mtl', f'newmtl C\nNi 2\nnewmtl A\n{low}\nnewmtl B\nNi 1.5\n')
    assert check(source, delivery) is expected
