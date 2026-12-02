# Local asset preparation

This first implementation packages a closed STL solid as GLB for the APP guide's
input workflow. It does not generate CAD, compress geometry, create textures or
validate AeroPyle compatibility. Existing CAD tessellation can provide the input;
retain its STEP reference and tessellation settings separately until lineage is
integrated.

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements-beta.txt
env -u PYTHONPATH .venv/bin/python scripts/prepare_beta_asset.py \
  input.stl artifacts/beta/case_001 \
  --unit mm --up-axis z --licence Apache-2.0 --source-id case_001
env -u PYTHONPATH .venv/bin/python -m pytest tests/test_beta_asset.py -q
```

Declare units, up axis and data rights from the actual source. There is no unit
inference. Output follows [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)
metre units and Y-up convention; Z-up input maps `(x,y,z)` to `(x,z,-y)`.
The output directory must be new. It contains preserved `source.stl`,
`visual.glb` and `manifest.json`, or failure diagnostics if export fails.
GLB float32 round-trip bounds, volume and triangle count are checked.

The initial box control became larger after conversion (684-byte STL to
1,528-byte GLB). This is expected container overhead for a tiny mesh, not a
compression benchmark. Compare optimization results only after AeroPyle has
actually run. Source licence declarations are recorded, not independently
verified by this tool. No files are uploaded by the script.
