# Choosing a wall and policy for offset-datum requests

This offline consumer considers four combinations of forearm wall (3.5 or 4 mm) and policy (frozen radial or training-only lateral adapter). It requires a caller-selected roster of the two predeclared authored targets. Each run started independently from its wall's commissioned state and had a 0.5 s deadline. The seam-gauge archive supplies mass and initial state lineage only; its development outcomes contribute no scores.

Eligibility requires an executed pass for every requested target, all archived simulation gates, and inclusive caps on forearm mass, tracking error, peak stress and peak requested torque. Abstention is a known failure to cover the required request; its physical outcomes stay null. Missing measured evidence or an omitted cap otherwise leaves eligibility unknown. The feasible frontier minimizes all four quantities, using the worst observed value over required targets.

| Required targets | Limits | Eligible wall and policy frontier |
|---|---|---|
| Both | 0.36 kg, 1 mm, 100 kPa, 4 N·m | Empty; all four combinations abstained off-axis |
| Lateral only | Same limits | Both walls with the adapted policy |
| Lateral only | Lower stress cap to 85 kPa | 4 mm, adapted |
| Lateral only | Lower torque cap to 3.6 N·m | 3.5 mm, adapted |
| Lateral only | Apply both lower caps | Empty |

For the lateral target, the 3.5 mm and 4 mm arms weighed 0.310662 and 0.351901 kg, reached errors of 0.691618 and 0.696180 mm, and required 3.519664 and 3.621482 N·m. Peak stress fell from 89.174835 to 81.291572 kPa with the thicker wall. These illustrative scenarios reuse two synthetic evaluation requests; they do not qualify hardware or estimate field success rates.

Run `.venv/bin/python -m projects.manipulator.embodiment_lateral_policy_design_choice --mass-kg .36 --error-m .001 --stress-pa 100000 --torque-nm 4`. Both-target report SHA-256 including the trailing newline: `6a743403681472b525cf376702590b231453ffcc1d5649a18302bc8764fdbd9f`. Add `--required lateral` for the restricted target roster.
