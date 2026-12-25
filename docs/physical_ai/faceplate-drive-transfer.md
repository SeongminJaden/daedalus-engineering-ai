# Two-drive transfer to stepped faceplate fiducials

The synthetic fixture center is (452, 183, 26) mm in the base frame. Add offsets −(4, 3, 1) and +(4, 3, 1) mm to define two ordered inspection marks, with deadlines of 0.5 and 1.0 s after commissioning release. Both marks were fixed before inference. The geometry defines desired TCP positions; optical sensing and contact are outside this experiment.

The same 3.5 mm short forearm, 125 g TCP load and frozen rail-axis policy cascade apply to both shoulder drives. The AK10 and AK80 references use ideal output-side rotor inertia of 0.0081162 and 0.2312192 kg·m² respectively. Reuse each drive’s own qualifying commissioned release after checking its movement and hold hashes. This deliberately shares start states with earlier drive studies. The experiment checks the new goals and requests from achieved FK against the pinned source bank of 137 target positions and 194 displacements. The authored task is evaluation-only and contributes no training examples.

Eligibility requires the existing 1.30 kg forearm-plus-drive budget and both observed task passes. Issued commands would use sequential position IK, 32 Hz control and a 256 Hz plant. Physical checks include 4 N·m clipping, a 1 mm tracking limit, a 100 kPa beam stress limit, 0.5 µm displacement and sampled nonadjacent stock clearance. A missing command bypasses execution and blocks its successor.

Both designs passed the mass screen (AK10 1.270662 kg, AK80 1.160662 kg). At the first mark their respective gate margins were +5.078595 and +5.078097 mm outside the model’s accepted region. Neither issued a command. The two second marks remained blocked, yielding zero observed executions across four required design–mark pairs. No design qualifies, and task tracking, load and clearance remain unassessed for this family. The two similar margins cannot establish equivalent mechanical performance.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_faceplate_drive_transfer`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_faceplate_drive_transfer.py`.
