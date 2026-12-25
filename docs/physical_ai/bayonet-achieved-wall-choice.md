# Bayonet wall and release-protocol decision under alternative force requirements

The short 3.5 and 4.0 mm forearms use the same AK10 inertia, 125 g payload, fixture plane, six-joint governor, 1 kHz controller and 2 kHz plant. Each design begins from its own achieved post-hold state. These are paired design and release-protocol outcomes; their preparation schedules and initial states differ. The comparison uses one reused task family.

The 4 mm nominal and overload cases and the 3.5 mm overload case are hash-linked archived executions. A single additional 3.5 mm nominal replay fills the missing six-joint case at 0.75 N. Force scoring uses each raw request and the posture-dependent governed target separately. Every eligible case must complete and pass torque, sampled beam stress and displacement, and five-tick stock checks.

Three explicit requirements are evaluated: raw nominal only, raw nominal plus raw overload, and raw nominal plus governed overload. The lightest eligible forearm is chosen for each. Missing force or physical evidence leaves a design unassessed unless an observed failure already excludes it. The overload request is 2 N; a governed overload pass only measures tracking of the reduced target. Hardware capacity and continuous clearance remain unassessed.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_achieved_wall_choice`. Test with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_achieved_wall_choice.py`.

| Wall | Forearm mass | Nominal terminal force | Nominal peak stress | Overload terminal force | Overload peak stress |
|---|---:|---:|---:|---:|---:|
| 3.5 mm | 310.662 g | 0.749999 N | 106.3242 kPa | 0.976938 N | 106.3249 kPa |
| 4.0 mm | 351.901 g | 0.749999 N | 93.2107 kPa | 0.794039 N | 93.2107 kPa |

The 4 mm protocol was the sole eligible option for nominal-only and nominal-plus-governed-overload requirements. Neither option met the raw 2 N requirement. The 3.5 mm wall saved 41.238 g but exceeded the 100 kPa stress limit even on the nominal request. Both combinations reached the 3.50 N·m torque ceiling.
