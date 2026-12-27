# Surface-normal controls for synthetic robot meshes

The [local controls](beta-surface-normal-controls-v1.json) apply the same orientation-preserving affine transform to the WEB seating bushing and the APP candidate grating tube. Face normals computed from transformed triangles provide the reference. The inverse-transpose normal agrees to numerical precision. Directly transforming normals is the intentionally incorrect control.

On the 12,288-face bushing, direct transformation gives a maximum angular error of 3.543° and an area-weighted mean of 1.655°. Under the oblique light, 924 face classifications change between lit and unlit. On the 32,768-face tube, the maximum error is 3.069° and the area-weighted mean is 2.209°. No lit/unlit classifications change for the four tested lights, although intensities differ.

The screen measures geometric face normals and diffuse intensity without textures, shadows or a renderer. It does not establish that either AeroPyle track transforms normals incorrectly. No service output, upload or APP run was used.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_beta_surface_normals
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_beta_surface_normals.py
```
