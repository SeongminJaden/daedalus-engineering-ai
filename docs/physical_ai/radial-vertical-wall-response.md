# Conditional inward-wall comparison at the placement-02 stress witness

Hold the archived 48-tick intervention's refined joint positions, velocities, applied torques and 125 g payload fixed. The source plant integrated at 512 Hz; its archive retained 49 controller boundaries at 32 Hz. The 96 left/right torque-side samples use the exact archived held commands. The unchanged 3.5 mm section reproduces every archived beam sample and the complete stock digest before the variant is evaluated.

Change only the forearm wall from 3.5 to 4.0 mm, growing inward within the 40 × 80 mm rectangular outer profile. The existing section constructor rebuilds the hollow section, mass, bending rigidity and inertia at 2700 kg/m³. Each model independently solves instantaneous acceleration given the same q, velocity and applied torque, then projects its own effective force and moment into the beam response. Thus acceleration and effective wrench may differ. The equivalent-static beam includes distributed gravity and inertia plus distal bodies and the TCP load. The CAD evaluator checks ten nonadjacent stock pairs on each of the 49 saved poses using each design’s solids.

The model can represent the section; manufacturing capability, interface fit, physical allowables and strength qualification remain unverified. The candidate has no integrated trajectory, tracking verdict, recomputed closed-loop control demand or successor execution. A passing structural screen would remain conditional on the imposed baseline history.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_wall_response`.

The modeled forearm mass rose from 0.310662 to 0.351901 kg (+41.238 g). Peak sampled stress fell from 100000.708973 Pa to 89383.969643 Pa, and peak forearm-tip displacement fell from 0.283036 to 0.252004 µm. The 4 mm conditional response passes the 100 kPa and 0.5 µm screens. All 490 stock comparisons per design had positive gap, with the same 0.603160 mm minimum. The heavier model’s subsequent closed-loop motion is unknown.
