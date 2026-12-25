# Two-fiducial seam-gauge benchmark

This newly authored synthetic evaluation task specifies two noncontact inspection fiducials in a world frame coincident with the arm base: (460, 180, 20) mm and (460, 205, 20) mm. A 25 mm lateral traverse connects the two specified positions. The family, coordinates, target order and two 16-tick deadlines were declared before the first policy query. The evaluator checks that neither target appears in the original terrace/dogleg training goals or task knots. The task is distinct from the arch, shelf-lift and vertical-approach families. Its initial state intentionally reuses prior commissioning evidence, so this is an authored evaluation rather than a blind sample of deployment tasks. Only TCP position is scored; there is no sensor or seam-contact model.

Each short arm begins at its own hash-verified 2.50 s achieved joint position, velocity and controller reference. At each site the same frozen radial policy sees actual FK and the same world target. An issued command uses carried-seed position IK and up to 16 ticks of loaded feedback on that design, with a 125 g TCP load, 32/256 Hz controller/plant, gains 36/12 and ±4 N·m torque clamp. The supervisor stops on abstention, IK failure or any failed dynamic gate.

| Wall | First-site error at 3.00 s | Peak requested torque | Peak stress | Minimum sampled gap | Second request beyond support |
|---|---:|---:|---:|---:|---:|
| 3.5 mm | 0.385122 mm | 3.451751 N·m | 88.055415 kPa | 51.767498 mm | 7.693273 mm |
| 4 mm | 0.386283 mm | 3.552261 N·m | 80.284612 kPa | 51.767367 mm | 7.694415 mm |

Both designs passed the first deadline and abstained on the second request. Neither completed the task. The second site's IK, tracking, stress and stock states are null; the 3.50 s timestamp is its scheduled deadline. There was no teacher fallback, refitting or timing search.

Run `.venv/bin/python -m projects.manipulator.embodiment_radial_seam_gauge`. Task digest: `523107cc68ff5b3ece53088771c18647e76fcf6ca2688ad7b5a9c52ef5803b3f`. Canonical report SHA-256, including the trailing newline: `8d2ada5ba8786e284ef868ec75576f7194cb1cc6cb81c09a7194608546bcbda3`.
