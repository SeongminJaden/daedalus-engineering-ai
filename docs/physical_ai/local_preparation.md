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

## Collecting an obtained result

```bash
env -u PYTHONPATH .venv/bin/python scripts/collect_beta_result.py \
  artifacts/beta/case_001 downloaded_result.glb artifacts/beta/result_001 \
  --job-id actual_job_id --tool actual_tool --version actual_version
```

The collector verifies the original GLB against its manifest, preserves the
result bytes and source manifest, and records hashes, sizes, triangle counts and
bounds. Existing output directories are refused. Tool/version/job identifiers
are operator declarations, not independently authenticated service records.
Size and bounds do not establish fidelity, task success or runtime speed.
An identity/null control must report zero byte reduction. No files are uploaded.

## CAD reference with preserved lineage

The optional CAD path reuses the existing hollow-section exporter. It validates
STEP volume, tessellates the reimported STEP, and records hashes connecting STEP,
STL and GLB. It covers one family, not the full part-dataset engine.

```bash
uv pip install --python .venv/bin/python -r requirements-cad.txt
env -u PYTHONPATH .venv/bin/python scripts/prepare_beta_cad.py \
  artifacts/beta/hollow_001 --length .1 --width .02 --height .03 --wall .002
```

Dimensions are metres; default tessellation tolerance is 0.01 mm. The existing
CAD generator uses Y-up, retained in the output. No solver labels, texture,
collision mesh or robot task is generated. An interrupted case retains its
parameters and failure record; use a new case directory for a deliberate retry.
