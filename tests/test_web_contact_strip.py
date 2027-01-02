import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts import check_web_contact_strip
from scripts.web_contact_strip import build


@pytest.mark.parametrize('flatten', [False, True])
def test_strip_exit_status(tmp_path, flatten):
    source = tmp_path/'contact-strip-001.glb'
    source.write_bytes(build())
    lines = []
    for name, y in [('sparse', 0), ('dense', 30)]:
        lines.append('o '+name)
        for x in range(-40, 41, 10):
            z = .00008 if x == 20 and not (flatten and name == 'sparse') else 0
            for dx, dy in [(-5, -10), (5, -10), (5, 10), (-5, 10)]:
                lines.append(f'v {(x+dx)/1000} {(y+dy)/1000} {z}')
            lines.extend(['f -4 -3 -2', 'f -4 -2 -1'])
    with ZipFile(source.with_suffix('.zip'), 'w') as archive:
        archive.writestr(source.stem+'.obj', '\n'.join(lines))
    result = subprocess.run([sys.executable, str(Path(check_web_contact_strip.__file__).resolve())],
                            cwd=tmp_path, capture_output=True, text=True, timeout=5)
    assert result.returncode == int(flatten), result.stderr
    assert 'dense PASS' in result.stdout
    assert ('sparse FAIL corners 54 over 1um 6' if flatten else 'sparse PASS') in result.stdout
