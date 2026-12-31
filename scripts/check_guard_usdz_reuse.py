"""Compare static guard geometry reuse on the pinned WEB USDZ using OpenUSD."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def check(path):
    if sha256(path.read_bytes()).hexdigest() != 'c5c77bd2a4103f1e7ce7d69d2e502940893e6d730283f87493e214fc71b37e16':
        raise ValueError('Expected the original guard-rack-001 USDZ')
    with TemporaryDirectory() as folder, ZipFile(path) as z:
        z.extractall(folder)
        root = Path(folder) / 'model.usda'
        layers = [name for name in z.namelist() if name.startswith('geometries/')]
        if len(layers) != 18 or len({z.read(name) for name in layers}) != 1:
            raise ValueError('Expected 18 identical layers')

        def package(names):
            def run(*args):
                return subprocess.check_output(args, cwd=folder, timeout=15)

            out = Path(folder) / 'test.usdz'
            run('usdzip', out.name, *names)
            run('usdchecker', out.name)
            flat = run('usdcat', '--flatten', out.name)
            size = out.stat().st_size
            out.unlink()
            return size, flat

        full, before = package(z.namelist())
        text = root.read_text()
        for name in layers[1:]:
            text = text.replace('@./' + name + '@', '@./' + layers[0] + '@')
        root.write_text(text)
        shared, after = package([n for n in z.namelist() if n not in layers[1:]])
        if before != after or before.count(b'def Mesh ') != 18:
            raise ValueError('Composed guard geometry changed')
        print('Repeated payload:', 17 * len(z.read(layers[0])))
        print('Control, shared, saved (bytes):', full, shared, full - shared)


if __name__ == '__main__':
    check(Path(sys.argv[1]))
