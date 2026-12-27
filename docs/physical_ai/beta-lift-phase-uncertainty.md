# Coordinated lift with uncertain relative timing

The [local controls](beta-lift-phase-uncertainty-controls-v1.json) measure intervals in which each synthetic pin exceeds 15 mm lift. The second event clock may shift by ±50 ms. The screen evaluates interval endpoint alignments and the uncertainty endpoints to bound simultaneous lift duration exactly under this shift model.

The source has approximately 200–300 ms of overlap, so it meets the illustrative 190 ms minimum. A delayed second pin can lose overlap completely. The advanced control has at least 418.75 ms. These are synthetic time-warp controls, not observed service defects.

WEB review binds a declared workcell motion receipt. APP review also requires declared closed cloud-session evidence. The two tracks remain separate. The model shifts event times only, with the first track fixed. It does not establish contact, sensor timing or physical safety.

```sh
python -m scripts.screen_beta_lift_phase_uncertainty
python -m scripts.screen_beta_lift_phase_uncertainty --web RECEIPT.json RETURNED.glb
python -m scripts.screen_beta_lift_phase_uncertainty --app BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00
python -m pytest -q tests/test_screen_beta_lift_phase_uncertainty.py
```
