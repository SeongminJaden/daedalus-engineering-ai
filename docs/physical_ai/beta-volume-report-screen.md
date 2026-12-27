# Open and closed volume report controls

The [local controls](beta-volume-report-controls-v1.json) use archived WEB
inputs and returns for jobs 388 and 386. Mesh hashes must match the recorded
pairs. The open height field has 512 boundary edges and requires an unavailable
volume with a reason. The closed hollow block has two oriented shells with
positive containment margin and is eligible for a signed-volume screen.
The local source and return volumes are about 168.000 and 168.010 cm³.

Synthetic display controls accept an unavailable volume with a reason for
388 and a numeric volume for 386, while requiring surface and area metrics.
A numeric volume on 388 or a missing volume on 386 requires review.
The service's earlier issue 12 resolution remains unverified by a fresh
display review. No optimizer job was resubmitted.

The screen checks welded closure, winding and the supported shell containment
case. It does not certify self-intersection freedom, material properties or
the service's numerical estimator. Manual display transcription must include
the job and both hashes. A matching screen does not authenticate the display.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_beta_volume_report --controls
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_beta_volume_report 388 --display PRIVATE_DISPLAY.json
```

The source and return GLBs must be present in the authorized local
`artifacts/beta` archive. Use `--asset-root` for another archive with the
same directory layout. The meshes are not included with this study.

## Numeric display check

For a closed pair, the manual display must include
`volume_change_decimals` as an integer from 0 to 6. The screen compares the
signed percentage change against the local mesh-volume estimate within half
a displayed unit. A mismatch requires review of the service estimator and
rounding convention. It does not establish a service defect. A displayed
zero can be consistent at one decimal place and inconsistent at two.
The check is also a local control for a future authorized APP report review.
It does not establish that APP uses the same report estimator.
