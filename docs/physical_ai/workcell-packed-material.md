# Packed material channels on a workcell

The [synthetic fixture](../../scripts/study_workcell_packed_material.py)
assigns a packed material texture to twelve high-detail workcell bushings.
Independent spatial patterns encode occlusion in R, roughness in G and
metalness in B, following the [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html).
The material uses an occlusion strength of 0.8.

The local reviewer samples three barycentric positions per triangle with
nearest texel lookup and applies the material factors. It requires exact
triangle and UV correspondence. Triangle order and cyclic corner order may
change. Changed winding, transforms or geometry remain unresolved.

| Authored control | Roughness MAE | Metalness MAE | Occlusion MAE |
| --- | ---: | ---: | ---: |
| Identity | 0 | 0 | 0 |
| Swap G and B | 0.3992 | 0.3992 | 0 |
| Remove occlusion binding | 0 | 0 | 0.3273 |

The reviewer also reports per-node errors and measures default material values when maps and UVs are removed.

The [local report](workcell-packed-material-v1.json) covers 121,536 samples.
The [input plan](workcell-packed-material-plan-v1.json) records the 4,180,784
byte source and checks six archived source scenes without a match. The plan predates the WEB conversion below. No optimizer output or rendered lighting is measured.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material --plan
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material --output NEW_FILE.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_packed_material --candidate RETURNED_FILE.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_packed_material.py
```

[Material surface screening](workcell-material-surface.md) provides a sparse local control for changed tessellations. No service output was evaluated.

## WEB USDZ occlusion

On 29 December 2026 at 12:47 KST, Chrome 159.0.8154.113 on macOS 27.3
ran WEB Converter with Greneta and USDZ. The input was the original
synthetic workcell above. The download passed `usdchecker`.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| workcell-orm-001.glb | 4,180,784 | `60625af9935ae65b65e7641bbbb306b2d9b25946c3a8f83a5f8c47f399e2be50` |
| workcell-orm-001.usdz | 29,203,870 | `f89ca17307e79313d5b40e92f59cc0e5be36a280a5163bf0cd55a9b6514dc6e5` |

The [glTF strength rule](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/schema/material.occlusionTextureInfo.schema.json)
interpolates from unoccluded (1) to the sampled red value R. At strength
0.8, the expected factor is 0.2 + 0.8R. Material_40 connects the raw
red output of Texture_38_occlusion with scale 0.8 and no bias.
[UsdUVTexture](https://openusd.org/release/spec_usdpreviewsurface.html)
defaults bias to zero, yielding 0.8R. For R = 220/255 the factor falls
from 0.890196 to 0.690196 despite identical texture bytes.

Across twelve bushings, all 121,536 registered probes lost 0.2 in the
occlusion input. A local calculation adding 0.2 to the occlusion
reader alone reduced the maximum error below 2e-16. Roughness matched.
Ten metalness probes crossed nearest-texel boundaries under UV rounding.
That count depends on the diagnostic sampler. The uniform occlusion
offset also follows directly from the shader equations at identical UVs.
A renderer that consumes this input may darken indirect lighting.
No rendered brightness or physical camera error was measured.

### Archive check

Generate the source with the command above using `workcell-orm-001.glb`
as the output name. From the repository root, run the
[archive checker](../../scripts/check_web_workcell_orm.py) with that
source and the original download.

```sh
.venv/bin/python -m scripts.check_web_workcell_orm workcell-orm-001.glb workcell-orm-001.usdz
```

The checker verifies both SHA-256 values before reading the named USDA
layers. It prints the sample count, minimum and maximum signed errors,
mean absolute errors and frequencies of rounded error triples. Columns
are roughness, metalness and occlusion. Of 121,536 probes, 121,526 gave
(0, 0, −0.2). The remaining ten differed in metalness by −200/255 twice
and +200/255 eight times. A new export requires a fresh binding review.
