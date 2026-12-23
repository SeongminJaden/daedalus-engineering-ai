# Base-column stock mass and bending rigidity

The first section height that separated the base-column and forearm stock at all 84 sampled poses adds **0.32666 kg** to the modeled 150 mm column blank. The same base stock is used by both forearm variants. Its outer width stays 90 mm and its wall stays 5 mm. [CAD height trials](embodiment-arch-route-stock-height-v1.json)

| Column section property | 90 mm height | 171.5625 mm height | Ratio |
|---|---:|---:|---:|
| Cross-sectional area (mm²) | 1,700 | 2,515.625 | 1.480 |
| Mass per metre (kg/m) | 4.539 | 6.717 | 1.480 |
| Blank mass (kg) | 0.68085 | 1.00751 | 1.480 |
| Second moment about link Z (mm⁴) | 2,054,167 | 9,758,378 | 4.751 |
| Second moment about link Y (mm⁴) | 2,054,167 | 3,529,089 | 1.718 |

The model uses the column genome’s AlSi10Mg material entry, density 2,670 kg/m³ and Young’s modulus 70 GPa. Link X runs along the column, Y along section height and Z along width. The rectangular tube’s symmetry axes are principal axes. Multiplying each second moment by the fixed modulus gives the corresponding bending-rigidity ratio. The values describe uniform stock; loads, mounts, joint stiffness, strength and actuator performance remain unassessed. [Section results and source hashes](embodiment-arch-base-section-cost-v1.json)

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_base_section_cost`. The focused test checks each second moment independently by summing the four walls with the parallel-axis theorem.
