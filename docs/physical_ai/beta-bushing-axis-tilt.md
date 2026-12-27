# Bushing clearance under axis tilt

The [local controls](beta-bushing-axis-tilt-controls-v1.json) measure distance from an infinite cylindrical gauge axis to every triangle on one named bushing. The axis passes through the source midpoint. The nine poses include zero tilt and 1° and 2° at four azimuths. Each witness retains a face index, surface point and corresponding point on the axis. A negative clearance indicates surface intrusion into the modeled cylinder.

For the authored WEB seating source and 9.75 mm radius, zero tilt has 249.79 µm clearance. At 1° the sampled clearance is about −92 µm and at 2° about −437 µm. The intentional 2 mm translation changes the zero-tilt sign. The separate APP workcell uses a 9.98 mm radius. Its locally rounded animated control retains the sampled signs after static-bushing checks.

WEB review requires a declared matching receipt. APP review additionally requires declared closed cloud-session evidence and rejects animated or unsupported bushing deformation. The controls are synthetic, and no service output was evaluated. Infinite-cylinder clearance does not establish finite insertion, force, or continuous path feasibility.

```sh
python -m scripts.screen_beta_bushing_axis_tilt
python -m scripts.screen_beta_bushing_axis_tilt --web RECEIPT.json RETURNED.glb
python -m scripts.screen_beta_bushing_axis_tilt --app BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00
python -m pytest -q tests/test_screen_beta_bushing_axis_tilt.py
```

## Local clearance finding

The [draft helper](../../scripts/draft_beta_tilt_finding.py) reruns the receipt-bound review and selects one pose where the source has positive clearance and the return has negative clearance beyond an explicit local margin. It produces no draft for an unbound APP result or when no pose supports the finding. The margin is an analyst screen, not an official tolerance. Verify provenance and reproduction before submitting anything manually.

```sh
python -m scripts.draft_beta_tilt_finding --web RECEIPT.json RETURNED.glb --margin-um 1
python -m scripts.draft_beta_tilt_finding --app BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of 2026-12-27T00:00:00Z --margin-um 1
```
