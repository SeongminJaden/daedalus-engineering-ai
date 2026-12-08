# Flange insertion replay bundle

This is an expanded offline replay package for the same CAD identity and
insertion protocol in `flange-clearance-transfer-001.zip`. It is not a second
independent dataset or beta contribution. Do not submit this package or its
input mesh as another case.

## Purpose

This synthetic Daedalus case represents a robot flange being inserted over a fixed pin. The evaluator sweeps the mesh along X while shifting the pin along Y. It tests whether a coarse visual mesh changes a narrow insertion decision. The scenario is a geometry proxy for a robotics assembly task, not a simulated robot episode.

## Files

- `source.step` and `source.stl`: source references, with separate SHA-256 values in `dataset-manifest.json`. The preparation manifest identifies the STL as its source; the STEP file is an additional CAD reference.
- `input.glb`: 4,056 triangles, 73,852 bytes; 0.002 mm linear and 0.1 rad angular tessellation. This is the existing replay input, not a new WEB candidate.
- `control.glb`: 1,376 triangles, 25,616 bytes; same linear setting and 1.0 rad angular setting. This coarse control is for local interpretation and must not be submitted as a duplicate beta job.
- `protocol.json`, `sweep.py`, `samples.jsonl`: fixed pin and offset protocol, CPU evaluator, and reference labels.
- `part.json` and the two GLB manifests: parameter, unit, provenance and conversion metadata.

## Reference measurements

The nominal pin radius is 38.761212676685 mm. Positive gaps indicate geometric clearance for the stated rigid mesh; negative gaps indicate interference.

| Representation | 0 µm offset | 10 µm offset | 30 µm offset |
|---|---:|---:|---:|
| Input | +12.943 µm | +2.946 µm | −17.054 µm |
| Coarse control | −48.566 µm | −58.559 µm | −78.549 µm |

The signs change between representations at 0 and 10 µm. This replay checks whether mesh optimization preserves a task-relevant geometric decision, in addition to reducing bytes.

## Replay

Install NumPy and trimesh, then run:

```sh
python sweep.py input.glb protocol.json
python sweep.py control.glb protocol.json
```

The JSON output includes the mesh digest and signed minimum gap at each offset. Compare it with `samples.jsonl`.

## Limits

The labels are deterministic measurements on synthetic triangle meshes. They do not include tolerance distributions, compliance, friction, contact dynamics, control, visual sensing, successful robot insertion, or measured manufacturing variation. There is one CAD identity, already represented by `flange-clearance-transfer-001.zip`. The WEB optimizer has not run on this case, and GLB acceptance for the beta optimizer is unverified.
