# Inertia-aware shoulder control on the reused lateral target

The AK80-64 plant missed the lateral deadline when the computed-torque controller omitted its reflected shoulder inertia. This experiment adds the catalogue rotor inertia multiplied by the squared reduction ratio (0.2312192 kg·m²) to the controller's shoulder mass-matrix diagonal. The added torque is that inertia times the requested shoulder acceleration, including quintic feedforward and position and velocity feedback. The numerical value comes entirely from the physical model. There is no fit, gain adjustment or timing search.

A single additional 500 ms replay uses the same 3.5 mm forearm, achieved starting state, frozen policy endpoint, 125 g point payload, 32 Hz controller, 256 Hz midpoint plant, 36/12 gains and ±4 N·m cap. The unchanged zero-inertia and uncompensated AK80 controls come from the hash-pinned parent. Stress and displacement use the achieved state and applied torque on both sides of each update. CAD measures ten nonadjacent stock pairs at each controller tick.

| Controller and plant | Terminal error (mm) | Peak requested torque (N·m) | Peak stress (kPa) | 1 mm deadline |
|---|---:|---:|---:|---|
| Original, zero added rotor inertia | 0.69162 | 3.51966 | 89.175 | Passed |
| Original, AK80 rotor inertia | 1.09119 | 3.52845 | 89.087 | Failed |
| Inertia-aware, AK80 rotor inertia | 0.68576 | 3.71884 | 89.177 | Passed |

The compensated replay had zero clipped commands, 0.24072 µm maximum sampled tip displacement and 51.76749 mm minimum sampled stock gap. All original scenario limits passed. This is a conditional simulation on a reused development target under the assumed ideal rotor inertia and exact identified model. Independent task performance, commissioning with the installed drive, gearbox losses and thermal behavior remain unassessed.

Generate the report with `.venv/bin/python -m projects.manipulator.embodiment_lateral_rotor_compensation`. The JSON including its trailing newline has SHA-256 `4867d0d6c0f7662702d8fd2e4572066c0a3f949a857de45076a1670e6db8dd14`.
