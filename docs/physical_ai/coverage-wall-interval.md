# Wall thickness uncertainty in section selection

The [interval screen](../../projects/manipulator/embodiment_coverage_wall_interval.py)
applies illustrative −0.10, 0 and +0.10 mm wall offsets to each section
at fixed outer dimensions. It holds the archived root wrench fixed.
For axial and biaxial bending, the maximum absolute corner normal stress
scales between the minimum and maximum area and second-moment ratios.
The mass change uses the forearm section volume. Section properties and
nominal mass are checked against the donor designs.

With one guide-rail mark required, the nominal choice is 50 × 70 × 3.5 mm.
At −0.10 mm its fixed-wrench stress interval is 93.690–94.053 kPa, entirely
above the 92 kPa cap. The 40 × 80 × 3.56 mm section gives 88.978–89.408 kPa
at that offset and a maximum sampled mass of 1.173944 kg. The conditional
choice becomes the heavier section. This does not establish changed-plant
torque, tracking, policy coverage or continuous tolerance qualification.

The [report](embodiment-coverage-wall-interval-v1.json) seals the development
decision before transfer scoring. The clip-tower and offset-bore abstentions
remain unknown. No new closed-loop simulations or hardware measurements were
performed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_coverage_wall_interval
.venv/bin/python -m pytest -q tests/test_embodiment_coverage_wall_interval.py
```
