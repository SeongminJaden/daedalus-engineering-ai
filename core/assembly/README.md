# core.assembly: links, joints, kinematics and statics

Extends the project from a single part to a multi-body assembly.

| module | role |
|---|---|
| `frames.py` | coordinate conventions and homogeneous transforms |
| `model.py` | Link, Joint, Assembly; open-chain tree validation |
| `kinematics.py` | forward kinematics, geometric Jacobian, damped least squares IK |
| `statics.py` | holding torques and per-link load cases |

## Conventions, fixed so nothing has to guess

Right-handed frames, SI units. World frame is x forward, **y up**, z out of the
plane, and gravity acts along **-y**. That matches `configs/default.yaml` and
the beam model, where the section height and the tip load both run along y.
Choosing z-up here would have silently flipped the load direction relative to
every structural result already in the project.

A revolute joint rotates about its own axis, positive by the right-hand rule.
`joint_torques` returns the **actuator torque required to hold the pose**: a
horizontal arm with a downward payload needs positive torque to hold it up.

## What is checked, and against what

- **Forward kinematics** against the two-link closed form. The implementation is
  axis-and-origin based and knows nothing about planar arms, so the closed form
  is an outside check rather than a restatement. Agreement is to 1e-12.
- **Jacobian** against central differences of the FK, to better than 1e-6.
- **IK** by round trip: the solution goes back through FK and must reproduce the
  target. Unreachable targets are reported as failures rather than returned as
  confident wrong answers.
- **Static torques** against hand-computed moment sums, including each link's
  own weight at mid-span. Agreement is to 1e-12.

### One bug worth recording

The geometric Jacobian formula `Jv = z x (p - p_joint)` is only valid for a
point that the joint actually moves. Applied to every joint regardless, an
inboard link's centre of mass picks up a sensitivity to an outboard joint that
cannot move it. The resulting torque error was under 1%, which is small enough
to look plausible in a result table; the hand-computed moment sum is what caught
it. `supporting_joints` now restricts the columns, and a test pins it.

## Statics only

There is no inertia, no Coriolis term, no acceleration torque, no friction, no
backlash and no joint compliance. Everything is a rigid body on an ideal joint.

That covers "hold this pose against gravity and a payload", which is what sizes
a **link**. It does **not** size a **motor or a gearbox**: those need the dynamic
terms, and that is a later phase.

## Per-link load cases

Each link is checked as a cantilever carrying the `equivalent_tip_load_n` that
reproduces its **root bending moment**. Root moment drives bending stress and is
where the structure is critical, so matching it is the right equivalence for
sizing. It deliberately does not reproduce the distributed shape of self-weight
along the span, so a link whose own weight dominates its loading would need a
distributed-load model instead. For the payload-dominated cases here the tip
term dominates.

## Static payload across poses

For a point mass at the tool, the holding torque at each revolute joint
is affine in additional payload mass. Link and fixed tool weights contribute
to the intercept. The slope is the negative transpose of the tool position Jacobian applied to
gravity. For every supplied pose and joint, solve
`margin × |intercept + slope × mass| ≤ output limit`. Intersect those
intervals with nonnegative mass. A folded pose can impose a positive
minimum when the payload counterbalances link weight.

Use `static_payload_envelope(assembly, poses, limits_nm, density_kg_m3, margin=1.3)`
with pose names mapped to joint angles in radians and joint names mapped
to symmetric output limits. An infeasible interval has no endpoints.
A feasible interval without a finite upper limit means the sampled poses
place no upper bound on payload through gravity torque. Rates below
1e-12 N·m/kg in magnitude are treated as zero.

The [six-axis example](../../projects/manipulator/payload.py) uses the
starting link sections, a density of 2,670 kg/m³, and two configurations
in radians, [0, 0, 0, 0, 0, 0] and [0, 0.5, −1, 0, 0.5, 0].
Run from the repository root with a 3 kg target and a 1.3 torque multiplier.

```sh
python -m projects.manipulator.payload --limits-nm 10 25 18 5 6 5
python -m projects.manipulator.payload --limits-nm 10 30 18 5 6 5
python -m projects.manipulator.payload --limits-nm 10 30 18 5 8 5
```

| Assumed J2 / J5 limits (N·m) | Static upper bound (kg) | Limiting joint and pose | 3 kg within limits |
| --- | ---: | --- | --- |
| 25 / 6 | 2.666 | Shoulder, extended | No |
| 30 / 6 | 2.795 | Wrist pitch, bent | No |
| 30 / 8 | 3.098 | Elbow, extended | Yes |

### Fixed end effector

Pass `tool_mass_kg=0.5, tool_com_m=(0.08, 0.04, 0.0)` to
`static_payload_envelope` for a 0.5 kg gripper with a centre of mass
80 mm along local X and 40 mm along local Y from the tool origin. Both
parameters default to zero. Forward kinematics transforms this point into
world coordinates at each pose. Its position Jacobian maps the gripper
weight to the holding torque. The target remains the additional mass
carried at the tool origin. Include the gripper mass only once in the model.

```sh
python -m projects.manipulator.payload --limits-nm 10 30 18 5 8 5 --tool-mass-kg 0.5
python -m projects.manipulator.payload --limits-nm 10 30 18 5 8 5 --tool-mass-kg 0.5 --tool-com-m 0.08 0.04 0
```

| Gripper configuration | Additional static upper bound (kg) | 3 kg within limits |
| --- | ---: | --- |
| Bare arm | 3.098253 | Yes |
| 0.5 kg at the tool origin | 2.598253 | No |
| 0.5 kg with the specified offset | 2.499964 | No |

The extended elbow limits all three cases. Moving the gripper centre
reduces capacity by another 0.098289 kg. The CLI checks the target before
rounding, so a 2.5 kg target also exceeds the last bound.

### Joint output requirements at a target payload

Pass `target_kg=3.0` to `static_payload_envelope` to populate
`joint_requirements` in actuated joint order. For each joint, `required_nm`
is the largest absolute holding torque across the sampled poses multiplied
by the margin. The first pose attaining this peak supplies `limiting_pose`.
The difference `spare_nm = limit − required_nm` is negative for an
undersized joint. These values remain available even for infeasible designs.

With the offset gripper above, a 3 kg target and a 1.3 multiplier, the
two-pose screen gives the following joint-side torques.

| Joint | Peak pose | Limit (N·m) | Required (N·m) | Spare (N·m) |
| --- | --- | ---: | ---: | ---: |
| J1 base yaw | Extended | 10 | 0.000 | +10.000 |
| J2 shoulder | Extended | 30 | 31.893 | −1.893 |
| J3 elbow | Extended | 18 | 20.594 | −2.594 |
| J4 wrist roll | Extended | 5 | 0.000 | +5.000 |
| J5 wrist pitch | Bent | 8 | 7.957 | +0.043 |
| J6 tool roll | Extended | 5 | 0.000 | +5.000 |

Increasing either deficient limit alone leaves the other below its
requirement. With J2 at 32 N·m and J3 at 21 N·m, the same screen admits
3.014046 kg at most. The extended shoulder sets that upper bound.

```sh
python -m projects.manipulator.payload --limits-nm 10 32 21 5 8 5 --target-kg 3 --margin 1.3 --tool-mass-kg 0.5 --tool-com-m 0.08 0.04 0
```

These illustrative limits are joint-side assumptions. Drive and wiring
masses require separate modelling. Unchecked poses, acceleration, thermal
limits, collisions, strength and deflection can reduce usable capacity.
The calculation does not establish a rated payload.

### Sampled joint paths

The six-axis screen accepts a UTF-8 JSON object mapping unique waypoint
names to six angles in radians, ordered from J1 to J6. File order defines
the path. The default screen checks the extended and bent configurations.
With a custom path, each segment joins successive waypoints by linear
interpolation of the supplied joint angles, including their signs and
turns. Shared waypoints appear once. A sample label such as
`segment-1@1/2` identifies the midpoint of the first segment.

Save the following path as `path.json` and compare the endpoint screen
with a second run including one interior sample per segment.

```json
{
  "pick": [0, -0.8, 0, 0, 0, 0],
  "place": [0, 0.8, 0, 0, 0, 0]
}
```

```sh
python -m projects.manipulator.payload --limits-nm 10 25 18 5 8 5 --waypoints path.json
python -m projects.manipulator.payload --limits-nm 10 25 18 5 8 5 --waypoints path.json --interior-samples 1
```

| Checked poses | Static upper bound (kg) | Peak shoulder demand (N·m) | Shoulder spare (N·m) |
| --- | ---: | ---: | ---: |
| Pick and place | 4.088362 | 19.199860 | +5.800140 |
| Pick, midpoint and place | 2.665582 | 27.558023 | −2.558023 |

At 3 kg and a torque multiplier of 1.3, both endpoints pass. The arm
reaches horizontally at the midpoint and exceeds the shoulder limit.
The report records all sampled coordinates in `poses_rad`. With N waypoints
and K interior samples per segment, the screen evaluates N + (N − 1)K
poses. K defaults to zero. The screen allows up to 256 total poses and
64 KiB of input JSON. These sampled static checks exclude inertial loads
and cannot certify the continuous path between samples.

### Compare hollow link sections

Use `--compare-section LINK HEIGHT_M WIDTH_M WALL_M` once per changed link.
Each run compares the starting design with one candidate containing all
specified replacements. The six supported names are `base_column`,
`upper_arm`, `forearm`, `wrist_roll_body`, `wrist_pitch_body` and
`tool_flange`. Use positive outer dimensions and a uniform wall thinner
than half the smaller outer dimension. Python callers can pass
`section_overrides={"forearm": Section(.07, .05, .002)}` to `screen` using
[Section](../../projects/manipulator/arm.py).

These commands reduce the 4 mm walls to 2 mm at fixed outer dimensions.
Each pair uses the same sampled poses, 3 kg target, 1.3 torque multiplier,
0.5 kg offset gripper, material, link lengths and joint output limits.

```sh
python -m projects.manipulator.payload --limits-nm 10 30 18 5 8 5 --tool-mass-kg 0.5 --tool-com-m 0.08 0.04 0 --compare-section forearm 0.07 0.05 0.002
python -m projects.manipulator.payload --limits-nm 10 30 18 5 8 5 --tool-mass-kg 0.5 --tool-com-m 0.08 0.04 0 --compare-section forearm 0.07 0.05 0.002 --compare-section upper_arm 0.08 0.06 0.002
```

| Design | Link mass (kg) | Static payload bound (kg) | J2 demand change (N·m) | J3 demand change (N·m) |
| --- | ---: | ---: | ---: | ---: |
| Starting sections | 2.043955 | 2.499964 | 0 | 0 |
| Thinner forearm | 1.853105 | 2.538762 | −0.670968 | −0.201290 |
| Thinner forearm and upper arm | 1.589214 | 2.538762 | −0.995684 | −0.201290 |

The elbow limits all three designs in the extended pose. Removing material
upstream of the elbow reduces shoulder demand while leaving elbow demand
unchanged. None of these designs carries the full 3 kg target under the
specified static limits.

Link mass sums the six prismatic members and excludes the gripper and
payload. Deltas subtract the baseline from the candidate. Each joint's
demand uses its own peak over the shared poses. The payload delta is null
when either upper bound is unbounded or infeasible. The comparison also evaluates the two main arm tubes under the target load.

### Thin-link stress and deflection

The two section comparison commands above return `beam_peaks` for the
upper arm and forearm. The table gives maxima over the extended and bent
poses for the 3 kg target and the 0.5 kg offset tool. All maxima here
occur in the extended pose.

| Wall thickness, upper arm / forearm (mm) | Upper arm root stress (MPa) | Upper arm end displacement (µm) | Forearm root stress (MPa) | Forearm end displacement (µm) |
| --- | ---: | ---: | ---: | ---: |
| 4 / 4 | 1.041076 | 6.085284 | 0.931839 | 4.456297 |
| 4 / 2 | 1.019173 | 5.973546 | 1.678522 | 8.060076 |
| 2 / 2 | 1.858797 | 10.944229 | 1.678522 | 8.060076 |

Each tube is a uniform Euler–Bernoulli cantilever clamped at its own root.
Local X follows the span, Y the outer height and Z the outer width.
The load includes uniform tube self-weight, gravity on distal members,
payload at its specified tool-local center (the origin by default) and fixed tool weight at its transformed
centre of mass. Distal forces and couples act at the tube end. The
reported root normal stress is the maximum absolute corner stress from
axial load and biaxial bending. Local end displacement combines both
transverse bending components. Each metric records its own peak pose.

These are service-load estimates. The joint torque multiplier applies
only to actuator demand. Physical tool positioning also depends on joint
and mounting compliance. The beam comparison excludes torsional and shear
stress, local stress concentrations, buckling and dynamic loads.

### Bending displacement at the tool origin

In each sampled pose, the two tubes translate their ends and rotate the
distal structure. For a tube with local end displacement **u**, small end
rotation **θ** and link-to-world rotation **R**, its first-order contribution
in world coordinates is **R u + (R θ) × (p_tool − p_end)**. Both positions
in the lever arm come from the undeformed pose. We add the world vectors
for the upper arm and forearm, then take their Euclidean length.

The same section comparison commands print `tool_bending.poses` for each
design. Fields `direct_world_m`, `from_rotation_world_m` and `total_world_m`
are XYZ vectors in metres. The table uses downward magnitudes for the
extended configuration, where both contributions lie along world −Y.
The bent-pose column gives the magnitude of the combined vector.

| Upper arm / forearm walls (mm) | Extended direct (µm) | Extended from rotation (µm) | Extended total (µm) | Bent total (µm) |
| --- | ---: | ---: | ---: | ---: |
| 4 / 4 | 10.542 | 35.872 | 46.414 | 40.234 |
| 4 / 2 | 14.034 | 45.162 | 59.196 | 51.867 |
| 2 / 2 | 19.004 | 64.818 | 83.823 | 72.720 |

An independent unit-load calculation for the extended pose integrates
`M(x) (0.600 − x) / (E I)` over the upper arm and forearm, with x in metres
from the shoulder. The bending moment includes downstream weights, the
offset gripper, the payload and distributed tube weight. Three Gauss
points per span gave 46.414063 µm for the starting tubes and 59.195791 µm
for the thinner forearm. A separate regression uses identical tube
sections and checks the incremental point-load compliance against
`(reach³ − rigid_extension³) / (3 E I)`.

These estimates include both bending axes of the upper arm and forearm.
Joints, bearings, mounts, wrist members and the tool are rigid in this
calculation. Axial extension, torsional twist and dynamic deflection
require additional models. The reported peak applies to the supplied poses.

### Joint torsion under gravity

Supply six positive output-side torsional stiffnesses in J1–J6 order
(N·m/rad) to include elastic twist about each revolute axis. Without
stiffness measurements the existing rigid-joint screen remains available.
The following example uses hypothetical spring rates for a sensitivity
study, a 3 kg payload and the offset 0.5 kg gripper.

```sh
python -m projects.manipulator.payload --limits-nm 10 30 18 5 8 5 --tool-mass-kg 0.5 --tool-com-m 0.08 0.04 0 --joint-stiffness-nm-rad 20000 40000 30000 15000 15000 10000
```

At each pose, let τ hold the rigid arm against link, gripper and payload
gravity. With diagonal stiffness K, the passive angle change is
Δq = −K⁻¹τ. The tool-position Jacobian gives J Δq in world coordinates.
The service-load calculation adds this vector to the two tube bending
contributions at the same pose. The actuator torque margin only enters
the actuator sizing report.

| Pose | Joint contribution (µm, magnitude) | Combined tube and joint displacement (µm, magnitude) |
| --- | ---: | ---: |
| Extended | 648.585 | 694.999 |
| Bent | 558.618 | 598.789 |

The extended shoulder, elbow and wrist pitch angles change by −0.613319,
−0.528059 and −0.408038 mrad, respectively. Read all six signed values
and both displacement vectors under `tool_with_joint_compliance.poses`.
This first-order estimate assumes independent linear joint springs at the
operating load. Bearing tilt, backlash, control-loop compensation and
large-angle re-equilibration require separate characterisation.

Adding `--compare-section forearm .07 .05 .002` to the example separates
two competing effects at full reach. Removing 191 g from the forearm reduces
joint-induced sag from 648.585 to 638.742 µm. Tube bending increases from
46.414 to 59.196 µm. Together these give 697.938 µm of downward displacement
for the thin forearm, an increase of only 2.939 µm for these spring rates.

### Size joint stiffness for a displacement limit

Add `--tool-displacement-limit-m 0.0005` to the preceding stiffness
example to impose a 0.500 mm tool-position tolerance across the supplied
poses. Daedalus varies all six reference spring rates by the same positive
factor s. The torque check and the displacement check remain independent.

For each pose let **b** be the world displacement from bending and **j**
the joint contribution at the reference stiffnesses. The admissible
values satisfy `‖b + j / s‖ ≤ limit`. In the variable `u = 1/s`, this
intersects a line with the tolerance sphere. The common interval is the
intersection across all sampled poses. The solution preserves cancellation
between the two vectors. For example, a 2 mm bending displacement and
an opposing 3 mm joint displacement admit factors from 1 through 3 for
a 1 mm tolerance. Increasing stiffness beyond 3 exceeds that tolerance.

| Upper arm / forearm walls (mm) | Minimum common factor | Required shoulder stiffness (N·m/rad) | Limiting pose |
| --- | ---: | ---: | --- |
| 4 / 4 | 1.429905 | 57,196.20 | Extended |
| 4 / 2 | 1.449039 | 57,961.55 | Extended |

Using the unrounded minimum spring rates in the forward calculation
returned 0.500 mm in each design. Under `stiffness_sizing`, a feasible
result includes both interval bounds and their limiting poses. A null
maximum denotes an unbounded upper interval. If all poses allow every
positive factor, the lower bound is zero and no minimum positive rate
is attained. An infeasible result indicates that no finite positive
common scaling meets the supplied tolerance. The spring model and
first-order displacement assumptions still apply.

#### Replacing one joint spring

The same displacement-limit command reports a separate interval for each
joint under `stiffness_sizing.single_joint`. For joint i, Daedalus varies
only its term **jᵢ** / s. Tube bending and the signed Cartesian
displacements from the five unchanged joints form the fixed displacement.
Each interval covers every sampled pose. Its absolute bounds are in
N·m/rad. A zero lower bound is open because spring stiffness must be positive.

For the 3 kg payload, 0.5 kg tool and 0.500 mm tolerance above, the
extended pose governs each feasible replacement.

| Upper arm / forearm walls (mm) | Minimum shoulder stiffness if only J2 changes (N·m/rad) | Minimum elbow stiffness if only J3 changes (N·m/rad) |
| --- | ---: | ---: |
| 4 / 4 | 85,088.46 | 323,957.41 |
| 4 / 2 | 88,780.00 | 429,580.82 |

For both designs, changing J1, J4, J5 or J6 alone cannot meet the
tolerance. The full-precision J2 and J3 thresholds each reproduce
0.500 mm when applied individually in the forward model. Catalog
selection also requires a separate check of the actuator's torque rating.

#### Checking a proposed actuator set

With both output torque ratings and spring rates supplied, the CLI checks
the proposed actuators at the target payload. The following 3 kg design
uses a 0.500 mm tool displacement tolerance and a torque margin of 1.3.

```bash
python -m projects.manipulator.payload --limits-nm 10 32 21 5 8 5 \
  --target-kg 3 --tool-mass-kg 0.5 --tool-com-m 0.08 0.04 0 \
  --joint-stiffness-nm-rad 20000 90000 30000 15000 15000 10000 \
  --tool-displacement-limit-m 0.0005
```

| Shoulder / elbow ratings (N·m) | Shoulder stiffness (N·m/rad) | Peak displacement (mm) | Result at sampled poses |
| --- | ---: | ---: | --- |
| 32 / 21 | 90,000 | 0.49056 | Pass |
| 30 / 18 | 90,000 | 0.49056 | Shoulder and elbow exceed rating |
| 32 / 21 | 40,000 | 0.69500 | Displacement exceeds tolerance |

The shoulder and elbow require 31.893 and 20.594 N·m including margin.
Each `joint_requirements` row gives the requirement, rating, signed spare
torque and governing pose. `design_screen.passes` requires every rating
and the maximum sampled tool displacement to pass at the supplied spring
rates. `stiffness_sizing` evaluates potential changes to those rates.

The same command returns `combined_payload_interval`, the closed range
of additional tip masses that meets both criteria at every sampled pose.
With 32/21 N·m shoulder/elbow ratings and 90,000 N·m/rad shoulder
stiffness, the range is 0 to 3.014046 kg, limited by torque in extension.
With the shoulder stiffness reduced to 40,000 N·m/rad, the range is 0 to
1.858930 kg, limited by tool displacement in extension.

At each pose the calculation solves `‖d₀ + m d₁‖ ≤ tolerance` for mass
m in kg. The unloaded vector d₀ includes the arm and fixed tool. The
unit-load response d₁ includes only the effect of 1 kg at the specified payload center.
The solver intersects these intervals with the static torque envelope and
m ≥ 0. Opposing vectors can produce a positive minimum payload. For
example, a signed response of 2 − m mm along one axis meets a 1 mm
tolerance from 1 through 3 kg. A null maximum denotes an unbounded
interval when feasible. The calculation uses the supplied spring rates
and sampled poses throughout.

### Output torque during a timed move

Move a 3 kg point mass at the tool origin by rotating the shoulder
from −0.4 to +0.4 rad. The other five joints hold their commanded angles.
A quintic time law gives zero velocity and acceleration at both ends.

```bash
python -m projects.manipulator.motion_torque \
  --start-rad 0 -.4 0 0 0 0 --end-rad 0 .4 0 0 0 0 \
  --duration-s .7 --payload-kg 3 --samples 21 --margin 1.3 \
  --limits-nm 10 32 21 5 8 5
```

| Joint | Output rating (N·m) | Holding peak (N·m) | Moving peak, 0.7 s (N·m) | Moving peak, 1.4 s (N·m) |
| --- | ---: | ---: | ---: | ---: |
| Shoulder | 32 | 27.56 | 40.71 | 29.81 |
| Elbow | 21 | 17.49 | 26.20 | 19.01 |
| Wrist pitch | 8 | 6.42 | 9.70 | 7.00 |

All peaks include the 1.3 margin. The 0.7 s motion overloads three joints
at the sampled peaks, while the 1.4 s motion passes all six ratings.
The tool acceleration includes both tangential and centripetal terms,
and the payload reaction enters the arm's inverse dynamics as
`m(g − a)`. Holding torques use the same poses and payload under gravity.
Moving RMS torque is unscaled and covers just the specified move.

These are sampled rigid-body estimates. At 81 samples the 0.7 s
shoulder peak rises from 40.71 to 40.85 N·m. The model omits gearbox
losses, reflected rotor inertia, friction, payload rotational inertia
and compliance. Motor thermal duty and joint speed require separate checks.

The command also returns the feasible `duration_interval` for the same
path, payload, torque margin and sample fractions. The 3 kg example
above requires at least **1.105512 s**. The shoulder reaches its 32 N·m
rating one quarter of the way through the move in elapsed time. Repeating
the motion 0.1 ms faster fails the torque screen. Repeating it 0.1 ms
slower passes. Both the 21- and 81-sample grids give this boundary.

At each sample the signed torque has the form `g + h/T²`, where g is
the holding torque and h is the inertial torque for the one-second
reference move. Intersecting the joint rating inequalities in `1/T²`
gives all feasible positive durations. Opposing gravity and inertial
torques can impose a finite maximum as well as a minimum. A null
maximum means any longer duration remains feasible. A zero lower bound
denotes an open endpoint. This interval covers the sampled output
torques; speed, travel between samples and motor thermal limits require
their own checks.

Grid alignment matters at sub-millisecond precision. A 64-sample grid
gave 1.105197 s and a 129-sample grid gave 1.105512 s. A separate local
search of the shoulder demand over time fractions 0.23 to 0.27 found a
stricter point at 0.246985, requiring 1.105584 s. Report the sample grid
with any inferred duration and retain margin for between-sample peaks.

#### Output shaft speed ratings

Repeat the 3 kg move above with `--speed-limits-rad-s 2 1 2 2 2 2`
and `--duration-s 1.4`. The shoulder's 1 rad/s rating raises the minimum
duration from the torque-only 1.105512 s to **1.500000 s**. The proposed
1.4 s move passes all six torque checks and reaches 1.071429 rad/s at
the shoulder. At 1.5 s it reaches exactly 1 rad/s and passes both checks.

The quintic's exact peak speed is `15 |Δq| / (8 T)`, halfway through the
move. This calculation covers the full time interval even on a grid
that omits its midpoint. The torque margin applies only to torque.
`combined_duration_interval` intersects the largest speed-derived
minimum with the sampled torque interval, including any finite torque
ceiling. Per-joint records report peak speed, rating and signed spare
speed. The six speed ratings represent constant symmetric output shaft
limits; motor torque–speed curves require additional drivetrain data.

#### Continuous output torque over a repeated cycle

Run the 3 kg move with `--duration-s 1.5 --speed-limits-rad-s 2 1 2 2 2 2
--continuous-limits-nm 8 26 18 4 7 4 --endpoint-dwells-s 0.5 1.0`.
One cycle travels to the end in 1.5 s, holds there for 1.0 s, retraces
the path in 1.5 s with the same payload, and holds at the start for 0.5 s.
The total period is 4.5 s.

| Joint | Cycle RMS (N·m) | Required with 1.3 margin (N·m) | Continuous rating (N·m) |
| --- | ---: | ---: | ---: |
| Shoulder | 20.069 | 26.089 | 26 |
| Elbow | 12.740 | 16.561 | 18 |
| Wrist pitch | 4.677 | 6.080 | 7 |

The cycle passes the peak torque and speed criteria. The shoulder falls
0.089 N·m short of its continuous requirement. A 27 N·m continuous
shoulder rating passes all three criteria for this period.

Cycle RMS is the square root of integrated squared output torque divided
by the period. Moving torque squared is integrated by trapezoids. In this
frictionless model the exact time-reversed return traverses the same
torques in reverse order. Each dwell contributes the squared gravity
holding torque at that endpoint times its own dwell duration.
`cycle.passes` evaluates the specified repetition period. Duration interval
fields continue to describe peak torque and optional speed constraints.
Winding temperature and gearbox thermal capacity require a loss and
cooling model.

#### Pick-and-place cycle with different leg payloads

Add `--return-payload-kg 0` to the 4.5 s cycle above to carry 3 kg to
the end and return empty. Payload exchange occurs immediately upon arrival,
with zero velocity and acceleration. The end dwell holds the **return**
payload; the start dwell holds the **outbound** payload. Load-transfer
impacts are outside this rigid-body calculation. Omitting the return
mass retains the outbound load throughout the cycle.

| Out / return payload (kg) | Shoulder outbound / return peak incl. margin (N·m) | Shoulder cycle RMS incl. margin (N·m) | Cycle result |
| --- | ---: | ---: | --- |
| 3 / 0 | 29.394 / 4.763 | 17.749 | Pass |
| 0 / 4 | 4.763 / 37.606 | 24.949 | Return peak exceeds 32 N·m |

The signed start and end shoulder holding torques in the 3 / 0 case are
19.525 and 3.267 N·m before margin. Each leg contributes its own integrated
squared torque to cycle RMS. `cycle.passes` checks peak torque on both
legs plus any supplied speed and continuous ratings. The top-level move
and duration interval fields describe the outbound leg.

#### Different travel times for delivery and return

Keep the 3 kg outbound leg at 1.5 s, both endpoint dwells at 0.5 / 1.0 s,
and the empty return load. Add `--return-duration-s 1.0` or
`--return-duration-s 2.0` to change only the return travel time. Without
this option both legs use `--duration-s`.

| Empty return (s) | Period (s) | Shoulder return peak incl. margin (N·m) | Shoulder return speed (rad/s) | Shoulder cycle RMS incl. margin (N·m) | Result |
| ---: | ---: | ---: | ---: | ---: | --- |
| 1.0 | 4.0 | 5.171 | 1.500 | 18.763 | Return exceeds 1 rad/s rating |
| 2.0 | 5.0 | 4.663 | 0.750 | 16.895 | Pass |

The inertial torque scales with the inverse square of each leg's own
duration. Peak speed scales with its inverse. Each leg's mean squared
torque receives its actual travel time as its integration weight, while
the two dwell times retain their separate endpoint holding loads.
Return peak timestamps are seconds from the start of the return leg.

### Choosing tube wall gauges at fixed outer dimensions

For a 3 kg payload and a 0.5 kg tool, compare 2, 3 and 4 mm wall gauges
for **both** hollow tubes. The following example imposes a 1.32 MPa
allowable root normal stress, a 60 µm tool bending allowance and six
output torque ratings. These are example design requirements.

```bash
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .002 .003 .004 --forearm-walls-m .002 .003 .004 \
  --stress-limit-pa 1320000 --tool-limit-m .000060 \
  --limits-nm 10 32 21 5 8 5 --target-kg 3 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0
```

| Upper / forearm (mm) | Modeled arm link mass (kg) | Peak tube stress (MPa) | Peak tool bending (µm) | Result |
| --- | ---: | ---: | ---: | --- |
| 2 / 2 | 1.5892 | 1.859 | 83.823 | Stress and displacement exceed allowance |
| 4 / 2 | 1.8531 | 1.678 | 59.196 | Forearm exceeds stress allowance |
| 3 / 3 | 1.8204 | 1.312 | 58.813 | Lightest passing pair |
| 4 / 4 | 2.0440 | 1.041 | 46.414 | Pass |

The solver evaluates all nine combinations at the extended and bent poses,
including each candidate's self-weight. It selects the lowest total link
mass among the passing pairs. Each row records the governing tube and
pose for stress, the pose of peak tool displacement, and the torque verdict.
A null selection means every tested pair failed at least one requirement.
Custom named poses use the same `--waypoints` JSON format as the payload
screen. Up to eight gauges per tube are supported.

The bending model uses rectangular tube section properties, linear elastic
beam response and rigid joints. Plate buckling, local joint stresses,
fatigue and manufacturing minimum wall thickness require separate checks.

#### Manufacturing wall undersize

Add `--wall-undersize-m .0002 .0002` to the nine-pair example to screen
a 0.2 mm loss in either tube wall at fixed outer dimensions. The nominal
3 / 3 mm choice gives the following results when each tube independently
takes its nominal or reduced thickness.

| Actual upper / forearm wall (mm) | Modeled link mass (kg) | Peak root stress (MPa) | Tool bending (µm) |
| --- | ---: | ---: | ---: |
| 3.0 / 3.0 | 1.82041 | 1.3120 | 58.813 |
| 2.8 / 3.0 | 1.79394 | 1.3928 | 61.178 |
| 3.0 / 2.8 | 1.80126 | 1.3092 | 60.013 |
| 2.8 / 2.8 | 1.77479 | 1.3898 | 62.374 |

Thinning only the upper arm gives a higher root stress than thinning
both tubes: the thicker forearm retains more distal weight. With the
1.32 MPa and 60 µm allowances, **4 / 3 mm** is the lightest nominal pair
that passes all four endpoints. At 3.8 / 2.8 mm it weighs 1.90549 kg,
reaches 1.2502 MPa and deflects 53.076 µm.

Selection minimizes nominal link mass. Each endpoint rebuilds the tube
geometry, mass and section properties and checks torque as well as stress
and displacement. Candidate scalar measurements refer to nominal geometry;
pass flags cover all tested endpoints, with measurements and flags for
each case under `endpoints`. This discrete screen does not establish a
bound for intermediate wall thicknesses, spatially varying wall loss,
torsion or local plate buckling.

#### Gauge selection with compliant joints

To include output joint flexibility, give six spring rates in J1 to J6
order. Each candidate and manufacturing endpoint gets its own gravity
torques, joint rotations and tool displacement. At each pose the solver
adds the signed joint and tube displacement vectors in world coordinates
before computing their magnitude. `--tool-limit-m` then limits the
combined displacement. Omitting the rates retains the rigid-joint model.

```bash
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .003 .004 --forearm-walls-m .003 .004 \
  --stress-limit-pa 2000000 --tool-limit-m .000500 \
  --limits-nm 10 32 21 5 8 5 --target-kg 3 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --wall-undersize-m .0002 .0002 \
  --joint-stiffness-nm-rad 20000 90000 30000 15000 15000 10000
```

| Nominal upper / forearm (mm) | Nominal tube-only bending (µm) | Nominal total (µm) | Largest total over four endpoints (µm) |
| --- | ---: | ---: | ---: |
| 3 / 3 | 58.813 | 499.419 | 502.257 |
| 3 / 4 | 54.730 | 498.055 | 500.363 |
| 4 / 3 | 50.568 | 491.993 | 493.784 |
| 4 / 4 | 46.414 | 490.559 | 491.811 |

At 500 µm the rigid-joint model selects 3 / 3 mm. Including the given
joint stiffnesses selects 4 / 3 mm. For the 3 / 3 mm pair the nominal
arm passes, but at 2.8 / 2.8 mm the extended arm exceeds the tolerance
by 2.257 µm. `displacement_passes` reports the selected model's verdict;
`bending_passes` retains the tube-only comparison for diagnosis.

### Checking a shortlisted section in motion

The nominal 4 / 3 mm design selected by the compliant-joint gauge example
retains the reference 4 mm upper arm. Pass the forearm dimensions to
the timed motion screen to rebuild its mass, gravity torque and inertia.
Use one `--compare-section` per changed tube. Both designs follow the
same joint-space path with identical loads and durations.

```bash
python -m projects.manipulator.motion_torque \
  --start-rad 0 -.4 0 0 0 0 --end-rad 0 .4 0 0 0 0 \
  --duration-s .7 --payload-kg 3 --return-duration-s 1.4 --return-payload-kg 0 \
  --limits-nm 10 40.5 26.1 5 10 5 --compare-section forearm .07 .05 .003
```

| Nominal upper / forearm (mm) | Link mass (kg) | Shoulder outbound peak (N·m) | Elbow outbound peak (N·m) | Shoulder cycle RMS (N·m) |
| --- | ---: | ---: | ---: | ---: |
| 4 / 4 | 2.04395 | 40.709 | 26.198 | 12.921 |
| 4 / 3 | 1.95030 | 40.309 | 26.076 | 12.742 |

At the example shoulder and elbow ratings of 40.5 and 26.1 N·m, the
21-sample calculation puts the candidate below both ratings. This
classification changes with finer sampling. With 65 samples, the candidate
elbow reaches 26.162 N·m. With 129 samples, the shoulder and elbow reach
40.448 and 26.164 N·m, so the elbow exceeds its rating. The reference arm
reaches 40.849 and 26.287 N·m on the same grid. Increasing outbound time
to 0.71 s gives 40.036 and 25.891 N·m for the candidate and passes the
129-sample round-trip check. Reproduce with `--samples 129` and vary only
`--duration-s`. These sampled peaks are lower bounds on continuous-time
peak demand. The peaks include a 1.3 torque margin; cycle RMS
is unscaled. `delta_by_joint` reports candidate minus reference on each
axis. For an undersize case, pass the actual reduced dimensions reported
by the wall selector. Loads here use rigid-body inverse dynamics; the
wall selector separately evaluates static stress and elastic displacement.

#### Refining a sampled torque peak

Add `--refine-peaks` to the shortlisted-section command above. Starting
from 21 uniform samples, the solver evaluates the rigid-body equations at
six additional path positions in this example. At 0.70 s, the candidate
shoulder and elbow reach **40.450 and 26.166 N·m**. The elbow exceeds
26.1 N·m. At 0.71 s they reach **40.037 and 25.893 N·m**, and both
legs pass the peak check.

For each joint and leg, a three-point quadratic fit around the largest
sampled absolute torque proposes a time to check. If the largest sample
is at an endpoint, the adjacent interval midpoint is checked. Flat
traces contribute no probes. The reported peaks come from evaluations
of the dynamics, including all original samples. Each arm design uses
at most 12 extra evaluations. `peak_sample_count` gives the actual
number of evaluated positions. Outbound duration bounds also include
those positions. RMS integration keeps the original uniform grid.

This local search can miss a separate peak between coarse samples.
Agreement with a finer grid is evidence of convergence for a particular
motion; the reported peaks remain lower bounds on continuous demand.

#### Mechanical work and power at the output shaft

Each joint reports `outbound_shaft` and, when a return leg is requested,
`return_shaft`. Instantaneous shaft power is signed load torque times
signed shaft velocity. Positive work supplies mechanical energy; negative
work absorbs it. A joint holding torque at zero speed contributes zero
mechanical work, including both endpoint dwells.

For the reference 4 / 4 mm arm, the 0.70 s shoulder move carrying 3 kg
and the empty 1.40 s return give the following results with 21 samples
and `--refine-peaks`.

| Shoulder output | Outbound | Return |
| --- | ---: | ---: |
| Peak driving power (W) | 52.702 | 0 |
| Peak braking power (W) | 0 | −3.800 |
| Driving work (J) | 16.510 | 0 |
| Braking work (J) | 0 | −2.762 |

Work uses linear interpolation of power on the uniform leg grid, splitting
segments at zero crossings before integrating the positive and negative
areas. Net work is their signed sum. Sampled power peaks also include
any torque-refinement sites; those sites target torque extrema, so finer
sampling can reveal a larger power peak. All shaft figures use physical
torque before the design margin. Electrical consumption and recoverable
braking energy depend on drivetrain and drive electronics efficiency.

Repeating this case with 129 uniform samples and the same refinement gives
52.712 W and −3.822 W for the two signed peaks. The respective work values
are 16.51015 J and −2.76215 J. Increasing the grid density changed each
leg's integrated work by less than 0.0001 J for this trajectory.

#### Concurrent shaft power across the arm

This four-joint move has some axes driving while others brake.

```bash
python -m projects.manipulator.motion_torque \
  --start-rad 0 -.4 .35 0 0 0 --end-rad .6 .4 -.5 0 .3 0 \
  --duration-s .85 --payload-kg 3 --return-duration-s 1.4 --return-payload-kg 0 \
  --limits-nm 10 40 26 5 10 5 --samples 21 --refine-peaks
```

| Mechanical output | Loaded outbound | Empty return |
| --- | ---: | ---: |
| Peak concurrent driving (W) | 43.748 | 1.678 |
| Peak concurrent braking (W) | −25.723 | −3.889 |
| Peak positive / negative net power (W) | 18.778 / 0 | 0 / −2.222 |
| Gross driving / braking work (J) | 19.300 / −12.465 | 1.300 / −2.895 |
| Net work (J) | 6.835 | −1.595 |

For each evaluated time the solver sums positive joint powers, negative
joint powers and signed joint powers separately, then finds each series'
extrema. The loaded leg's individual driving peaks sum to 46.097 W at
different times. Simultaneous driving instead peaks at 43.748 W at
0.340 s. The entire cycle supplies 20.600 J and absorbs 15.360 J at
the output shafts, giving 5.240 J net work.

The mechanical totals assume no particular electrical architecture.
Whether braking at one axis reduces bus demand at another depends on the
drive topology, efficiency and regeneration or dissipation hardware.
Power peaks include available refinement sites; work integrates the base
grid in time and preserves the individual shaft sign crossings.

#### Separate caps on concurrent driving and braking power

On the four-joint trajectory above, set the six torque ratings to 100 N·m
to isolate the power check and add `--driving-power-limit-w 45
--braking-power-limit-w 25`. Either cap can be supplied alone. Both
are nonnegative mechanical power magnitudes at the output shafts.

| Leg | Driving demand / cap (W) | Braking demand / cap (W) | Sampled verdict |
| --- | ---: | ---: | --- |
| 3 kg outbound | 43.748 / 45 | 25.723 / 25 | Braking exceeds cap by 0.723 W |
| Empty return | 1.678 / 45 | 3.889 / 25 | Pass |

Increasing the braking cap to 26 W passes the cycle at these sample
positions. The outbound net power stays nonnegative even when individual
joints absorb a combined 25.723 W. The cap therefore uses the concurrent
sum of braking magnitudes. Driving and braking limits are checked before
any cancellation between axes and use the physical torque without a design
margin multiplier. Each check reports demand, rating, signed spare power
and the sampled peak time measured from the beginning of its leg.
The cycle verdict includes both leg checks. Duration bounds still cover
the constraints listed in their respective torque and speed reports.
Sizing electrical supply or dissipation hardware requires a drive model.

A separate run with 129 uniform samples plus torque refinement gave
43.879 W driving and 25.720 W braking on the loaded leg. The 25 W
braking limit failed on both grids and the 26 W limit passed on both.

#### Joint acceleration limits

Repeat the 0.8 rad shoulder move with a 1 rad/s speed cap and a
2 rad/s² acceleration cap on J2.

```bash
python -m projects.manipulator.motion_torque \
  --start-rad 0 -.4 0 0 0 0 --end-rad 0 .4 0 0 0 0 \
  --duration-s 1.5 --return-duration-s 1.6 --limits-nm 10 32 21 5 8 5 \
  --speed-limits-rad-s 2 1 2 2 2 2 --acceleration-limits-rad-s2 10 2 10 10 10 10
```

The 1.5 s outbound motion meets its torque and speed limits but reaches
2.052801 rad/s² at the shoulder. The 1.6 s return reaches 1.804220 rad/s².
The outbound minimum duration rises from 1.500000 to **1.519671 s**.
At this duration the exact shoulder peak is 2 rad/s².

For a displacement Δq in time T, the quintic reaches peak acceleration
magnitude `(10/√3) |Δq| / T²` at time fractions `(3 ± √3)/6`. Each joint
therefore requires at least `sqrt((10/√3) |Δq| / a_limit)` seconds.
The CLI intersects the largest per-joint bound with the speed and sampled
torque duration bounds. Peak magnitude and signed spare acceleration are
reported separately on each timed leg. The limits refer to joint output
coordinates and are symmetric for acceleration and deceleration.

#### Joint jerk limits at move boundaries

Repeat the shoulder acceleration example with `--duration-s 1.6
--return-duration-s 1.8 --jerk-limits-rad-s3 20 10 20 20 20 20
--endpoint-dwells-s .5 1`. The shoulder's prescribed 10 rad/s³ limit
raises the minimum duration from 1.519671 to **1.686865 s**. Outbound
speed and acceleration pass at 1.6 s, while jerk reaches 11.718750 rad/s³.
At 1.8 s the return reaches 8.230453 rad/s³ and passes.

For normalized time u, jerk within the segment is
`60 Δq (1 − 6u + 6u²) / T³`. Its largest absolute value occurs at both
endpoints and equals `60 |Δq| / T³`. The per-joint minimum time is the
cube root of `60 |Δq| / j_limit`. The combined interval intersects this
with the other kinematic bounds and sampled torque constraints.

A dwell has zero jerk. Position, velocity and acceleration are continuous
at the join, but the one-sided jerk values can jump from zero to the
segment endpoint value. At a direct reversal the one-sided values can
also differ between legs. This test bounds those one-sided magnitudes;
a requirement for continuous jerk or bounded snap needs another time law.

#### Tool orientation under load

For a gripper or camera, a positional tolerance alone leaves orientation
unconstrained. In the compliant gauge-selection command, set
`--tool-limit-m .000550 --tool-rotation-limit-rad .001335`. With the
same 3 kg payload, offset tool and 0.2 mm manufacturing undersize, the
sampled peak angular errors are:

| Nominal upper / forearm (mm) | Nominal angular error (mrad) | Largest error among four endpoints (mrad) | Angular result |
| --- | ---: | ---: | --- |
| 3 / 3 | 1.339198 | 1.346149 | Exceeds limit |
| 3 / 4 | 1.331868 | 1.337173 | Nominal passes; manufacturing endpoint fails |
| 4 / 3 | 1.324395 | 1.329291 | Pass |
| 4 / 4 | 1.316930 | 1.320162 | Pass |

All four pairs meet the 550 µm position allowance in the sampled poses.
The angular allowance selects 4 / 3 mm as the lightest qualifying pair.
The model adds upper arm and forearm end-slope vectors in world
coordinates. With joint springs enabled, the angular Jacobian maps the
load-induced joint rotations into the same frame before summation.
The Euclidean norm gives the first-order angular error in radians.
The governing pose for orientation is selected independently of the
position and stress maxima. This calculation uses beam bending and
small rotations; tube torsion and local mounting flexibility remain
outside the model.

#### Pointing tolerance for a roll-insensitive tool

A beam emitter or axisymmetric gripper may tolerate rotation around its
own pointing direction. Use `--pointing-axis 1 0 1 --pointing-limit-rad
.000950` with the 550 µm compliant gauge example above, omitting the
full orientation limit when only pointing matters. The three direction
components are in the tool frame and are normalized. Both angular limits
can be supplied when a task specifies both.

For a small tool-frame rotation **θ** and normalized direction **a**,
the angular deviation is `‖θ × a‖`. Rotation parallel to **a** contributes
zero, while perpendicular rotation contributes its full magnitude.
Each manufacturing endpoint and each pose gets its own projection.

| Nominal upper / forearm (mm) | Nominal pointing error (mrad) | Largest endpoint error (mrad) |
| --- | ---: | ---: |
| 3 / 3 | 0.946956 | 0.951871 |
| 3 / 4 | 0.941773 | 0.945524 |
| 4 / 3 | 0.936489 | 0.939951 |
| 4 / 4 | 0.931210 | 0.933495 |

At 0.950 mrad the 3 / 3 mm pair passes nominally but fails after wall
undersize. The lightest pair meeting the pointing, position, torque and
stress requirements is 3 / 4 mm. This is an angular direction check;
a beam spot offset at a distant target also depends on tool translation
and the target geometry.

#### Positioning a tool axis on a target plane

For the 550 µm compliant gauge example, replace the full rotation
criterion with `--pointing-axis 1 0 1 --standoff-m .300
--target-offset-limit-m .000782`. The nominal target plane is fixed in
space for each pose, 300 mm forward of the nominal tool origin and
perpendicular to its nominal pointing axis. The goal is to place the
axis-plane intersection within a 782 µm radius of the nominal point.

| Nominal upper / forearm (mm) | Nominal offset (µm) | Largest offset among four endpoints (µm) |
| --- | ---: | ---: |
| 3 / 3 | 783.506 | 787.818 |
| 3 / 4 | 780.587 | 784.020 |
| 4 / 3 | 772.940 | 775.770 |
| 4 / 4 | 769.922 | 771.859 |

The lightest passing pair is 4 / 3 mm. The 3 / 4 mm pair meets the
target radius at nominal thickness but misses at a manufacturing endpoint.

For unit axis **a**, translation **t**, small rotation **θ** and
standoff L, the lateral offset is `t − a(a·t) + L(θ × a)`, expressed
in nominal tool coordinates. Axial translation has zero first-order
effect. Lateral translation and angular error can reinforce or cancel
before the vector norm is taken. Each candidate reports the signed vector
and governing pose. A zero standoff checks lateral translation alone.
An independent angular tolerance can be added with `--pointing-limit-rad`.

#### Qualifying a working-distance range

A camera or sensor can operate at several distances in a single task.
In the 550 µm compliant gauge example use `--pointing-axis 1 0 1
--standoff-range-m .100 .400 --target-offset-limit-m .000875` in place
of a single standoff and its tolerance. The closed 100–400 mm range
must meet an 875 µm radial allowance at every sampled pose and wall
endpoint.

| Nominal upper / forearm (mm) | Largest offset across poses, wall endpoints and working distance (µm) |
| --- | ---: |
| 3 / 3 | 883.006 |
| 3 / 4 | 878.573 |
| 4 / 3 | 869.765 |
| 4 / 4 | 865.209 |

The lightest passing pair is 4 / 3 mm. Its largest offset occurs at
400 mm. With the opposite tool axis, `--pointing-axis -1 0 -1`, the
same pair's maximum is 399.789 µm and occurs at **100 mm**. The angular
and translational contributions now partially cancel as distance increases.

For a fixed pose and geometry the signed target offset is affine in
distance. The norm at any intermediate distance is therefore no larger
than the greater endpoint norm, by the triangle inequality. Evaluating
both endpoints suffices for the entire distance interval in the first-order
model. The report identifies the governing distance and pose for each
geometry. Pose coverage and manufacturing wall checks remain discrete.
A range whose endpoints coincide reproduces the single-distance calculation.

#### Torsion of single-cell rectangular tubes

An offset tool mass can apply torque about the long axis of a link. The
wall selector's `--tube-torsion` option adds each tube's twist to the tool
rotation and propagates it to the tool position through the downstream
lever arm. Position, orientation, pointing and target-plane checks use
the combined response. Supplied joint springs also remain active.

```bash
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .003 .004 --forearm-walls-m .003 .004 \
  --stress-limit-pa 2000000 --tool-limit-m .001 --limits-nm 10 40 25 5 10 5 \
  --target-kg 3 --tool-mass-kg 1 --tool-com-m 0 0 .12 \
  --pointing-axis 0 0 1 --pointing-limit-rad .000022 --tube-torsion
```

The 1 kg tool with its centre of mass 120 mm off-axis produces 1.176798
N·m of axial torque in each tube at full extension. With 3 / 3 mm walls
the peak pointing error rises to 24.731 µrad, exceeding the 22 µrad
limit. At 3 / 4 mm the upper tube rotates 10.234 µrad and the forearm
11.492 µrad. Their sum, 21.726 µrad, passes. The 3 / 4 mm pair is the
lightest passing option. Omitting tube torsion selects 3 / 3 mm for the
same example. Each manufacturing endpoint recomputes its section and
loads. Signed per-tube torque, twist and wall shear stress are recorded
by pose. The stress limit still applies to root normal stress only.

The calculation assumes a uniform thin wall, a closed single cell,
an isotropic material, a straight prismatic tube and free warping away
from end constraints. For median-line area A and perimeter p it uses
`J = 4 A² t / p`, `θ = T L / (G J)` and `τ = T / (2 A t)`. It treats
thick walls, cutouts, restrained warping, corner stresses and local
buckling as separate design cases. [MIT Structural Mechanics, Torsion of Thin Closed Sections](https://ocw.mit.edu/courses/16-20-structural-mechanics-fall-2002/a58ea050460c29f7389ff55e084521ed_ho3.pdf)

#### Independent allowable torsional wall shear

For the 1 kg eccentric tool above, replace the pointing and tube-torsion
flags with `--torsional-shear-limit-pa 64000 --wall-undersize-m .0002
.0002`. The 64 kPa value is an illustrative design requirement. The
selector checks absolute wall shear in both tubes at every sampled pose
and wall endpoint, retaining the governing tube, pose and signed value.

| Nominal upper / forearm (mm) | Peak nominal shear (kPa) | Largest endpoint shear (kPa) | Result |
| --- | ---: | ---: | --- |
| 3 / 3 | 62.284 | 66.253 | Reduced forearm exceeds allowance |
| 3 / 4 | 48.452 | 50.628 | Pass |

With the arm extended, a 2.8 mm forearm wall carries the same 1.176798
N·m moment as its nominal 3 mm wall, but has less area to carry the
shear flow. The lightest passing nominal pair is 3 / 4 mm. The shear
gate can be used alone or with `--tube-torsion`, which independently
controls the inclusion of twist in displacement and orientation. Normal
stress and torsional shear receive separate checks. A combined yield or
fatigue assessment requires an appropriate failure criterion.

#### Combined root stress at the same tube and pose

Use the eccentric-tool example with `--stress-limit-pa 1600000
--torsional-shear-limit-pa 70000 --von-mises-limit-pa 1541000
--wall-undersize-m .0002 .0002`. These illustrative allowables screen
axial-plus-bending normal stress, torsional
wall shear, and their equivalent stress. The equivalent-stress option
can also be used without a separate shear allowable.

| Nominal upper / forearm (mm) | Nominal von Mises (MPa) | Largest endpoint von Mises (MPa) | Governing tube |
| --- | ---: | ---: | --- |
| 3 / 3 | 1.452520 | 1.542169 | Upper arm |
| 4 / 3 | 1.303511 | 1.382235 | Forearm |

The 3 / 3 mm pair meets both separate component allowables, but its
2.8 mm upper arm with a nominal forearm reaches 1.542169 MPa in extension.
The same upper-arm root carries 1.539965 MPa normal stress and 0.047588
MPa torsional shear. The larger 0.062284 MPa forearm shear belongs to a
different section. The selector chooses 4 / 3 mm.

Within the model, thin-wall torsional shear magnitude is uniform around
the perimeter. At the root fibre with the largest absolute axial and
biaxial bending stress σ, the equivalent stress is
`sqrt(σ² + 3 τ²)` with that tube's signed torsional shear τ in the same
pose. Each candidate geometry is evaluated before selecting the largest
result. Direct transverse shear, local corner and attachment stresses,
fatigue and buckling are outside this nominal ductile-material screen.
[Stanford ME111, plane-stress von Mises criterion](https://web.stanford.edu/class/me111/handouts/lecture_21.pdf)

#### Separate tensile and compressive principal-stress limits

Use signed principal stresses when the design specifies different
allowable magnitudes for tension and compression. Each link root has a
range of axial-plus-bending normal stresses over its corner fibres.
At each fibre the longitudinal normal stress σ and the same pose's wall
shear τ give principal stresses `σ/2 ± hypot(σ/2, τ)`. Both are
monotone in σ, so the highest-normal-stress fibre governs tension and the
lowest governs compression. Each limit is checked independently across
links, poses and wall endpoints. [Purdue ME 323, stress transformation](https://www.purdue.edu/freeform/me323/wp-content/uploads/sites/2/2024/04/Equation_sheet_FINAL_EXAM.pdf)

Save the two poses as `poses.json`:

```json
{"raised":[0,0.9,0,0,0,0],"lowered":[0,-0.9,0,0,0,0]}
```

```bash
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .003 .004 --forearm-walls-m .003 .004 --waypoints poses.json \
  --stress-limit-pa 3000000 --tool-limit-m .002 --limits-nm 100 100 100 100 100 100 \
  --target-kg 3 --tool-mass-kg 1 --tool-com-m 0 0 .12 \
  --principal-tension-limit-pa 990000 --principal-compression-limit-pa 1020000
```

The 3 / 3 mm pair reaches +1.010456 MPa at the lowered upper arm
and −1.010456 MPa at the raised upper arm. It fails the 0.99 MPa
tensile allowable and passes the 1.02 MPa compressive allowable.
The lightest passing pair is 4 / 3 mm, with extrema of +0.945994 and
−0.945994 MPa at the forearm. Each principal-stress record gives
the signed demand, its location and its margin to the supplied limit.
These are nominal material-stress checks; a compressive allowable does
not establish the tube's buckling resistance.

#### Global elastic column buckling

Using the raised/lowered pose file above, add `--buckling-k-factors 2 2
--buckling-min-factor 2` to enable a weak-axis Euler check. The first
effective-length factor belongs to the upper arm and the second to the
forearm. Here K = 2 represents an ideal fixed-free column assumption.
The actual support restraint must be established for the mechanism.
The minimum critical-to-applied load ratio defaults to one when omitted.

| 3 mm tube | Peak axial compression (N) | KL/r | Elastic transition KL/r | Result |
| --- | ---: | ---: | ---: | --- |
| Upper arm | 39.481 | 15.986 | 72.483 | Outside elastic Euler range |
| Forearm | 36.298 | 16.508 | 72.483 | Outside elastic Euler range |

The raised pose governs both links. In the lowered pose gravity puts the
tubes in axial tension. The short reference tubes are outside the elastic
column regime in compression. Accordingly, the screen gives no Euler
safety factor for them and excludes those candidates from the qualified
set. This result calls for a short-column or beam-column assessment; it
does not predict collapse under the applied load.

For a straight prismatic tube, the ideal critical load is
`π² E I_min / (K L)²`. The repository buckling model uses
`KL/r ≥ sqrt(2π²E/S_y)` as its elastic applicability criterion. The
screen uses the largest axial compressive force at each link root over
all sampled poses, including link self-weight. It conservatively treats
this maximum as uniform along the column. Tension-only cases have no
compressive demand. The model assumes centered compression and does not
resolve bending–compression interaction, imperfections, joint restraint,
or local wall buckling. [MIT, Elastic Buckling of Long Slender Columns](https://ocw.mit.edu/courses/2-002-mechanics-and-materials-ii-spring-2004/9aebe9fc6669d928aa716a5033cc9c9f_lab_1_s04.pdf)

#### Optional Johnson–Euler column model

Add `--buckling-model johnson-euler` to the preceding column example to
explicitly select a parabolic inelastic column curve below the transition
slenderness. Keep `--buckling-k-factors 2 2 --buckling-min-factor 2`.
The Euler-only option remains the default.

| Tube with 3 mm wall | Peak compression (N) | Johnson axial capacity (kN) | Capacity / axial load |
| --- | ---: | ---: | ---: |
| Upper arm | 39.481 | 206.310 | 5225.52 |
| Forearm | 36.298 | 175.226 | 4827.45 |

The isolated axial load screen passes for these two links. The large
ratios describe ideal centered compression; they cannot be used as
allowable payload multipliers. At slenderness λ below
`Cc = sqrt(2 π² E / Sy)`, the model uses
`σcr = Sy [1 − Sy λ² / (4 π² E)]`. At Cc it joins Euler at Sy/2 with the
same slope. Above Cc, the capacity uses Euler. Either branch uses the
weak-axis section property and the specified effective length. Tension
does not produce a compression load factor. [Mechanical design handbook, column design curves](https://booksite.elsevier.com/samplechapters/9780750642828/0750642823-S.pdf#page=155)

The example assumes isotropic ductile column behavior and uses the
material record's 263 MPa as-built AlSi10Mg yield value as a compressive
yield proxy. Use `--column-compressive-yield-pa` for a measured
compressive value in the relevant build direction and condition. The
report identifies the selected branch and yield input. Johnson's
empirical curve does not calibrate local wall crippling, print defects,
joint restraint or combined axial and bending collapse for this arm.

#### Local elastic buckling of compressed tube walls at the root

A whole-link column check does not resolve buckling of an individual flat
wall. To screen the walls at both tube roots, supply a plate coefficient
and a material compressive proportional limit. The following example
assumes k = 4 for a simply supported long plate in uniform longitudinal
compression and a **hypothetical** 180 MPa proportional limit.

```bash
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .001 .002 .003 --forearm-walls-m .001 .002 .003 \
  --target-kg 3 --limits-nm 100 100 100 100 100 100 \
  --stress-limit-pa 100000000 --tool-limit-m .1 \
  --plate-buckling-k 4 --plate-proportional-limit-pa 180000000
```

With 1 mm walls, the upper-arm side wall spans 79 mm between wall
midlines. Its greatest sampled root compression is 2.971 MPa, below the
42.394 MPa ideal elastic critical stress. The 1 mm forearm side wall
spans 69 mm and carries 2.660 MPa against 55.572 MPa. The generous
position and normal-stress limits isolate this example's plate criterion.

For plate span b, thickness t and Poisson ratio ν, the calculation uses
`σcr = k π² E (t/b)² / [12 (1 − ν²)]`. The solver resolves the signed
axial-plus-bending normal stress at both midline ends of each face, then
uses its largest compression as a uniform root-panel envelope. Each face
reports its own pose, compression and elastic critical stress. A tensile
face has no compressive demand. A compressed face whose ideal critical
stress exceeds the supplied proportional limit receives
`outside_elastic_range` and no elastic qualification. For example, the
2 mm forearm side wall gives 228.876 MPa; this flags the model's range
and does not predict failure at its 1.382 MPa applied root compression.

This screening assumes initially flat, isotropic, thin plates and a
user-justified edge restraint. Wall corners, imperfections, shear–compression
interaction, growth of buckles beyond onset and other stations along the
member need separate checks. [SSRC stability guide, plate elements in compression](https://www.ce.jhu.edu/cfs/cfslibrary/SSRC%20Guide%202009%20Ch%204%20plates%20Schafer%20version.pdf)

### Reading the wall gauge tradeoff table

The wall selector emits one `tradeoffs` row per nominal gauge pair. To inspect the
selection and the measurements responsible for rejecting the lighter pair, run

```sh
python -m projects.manipulator.wall_sizing --upper-walls-m .003 .004 --forearm-walls-m .003 \
  --wall-undersize-m .0002 .0002 --stress-limit-pa 1320000 --tool-limit-m .000060 \
  --limits-nm 10 32 21 5 8 5 --target-kg 3 --tool-mass-kg .5 --tool-com-m .08 .04 0 | jq '.tradeoffs'
```

The 3/3 mm pair saves 129.884 g relative to the selected 4/3 mm pair. At the
extended pose, reducing the upper wall alone gives the largest root stress,
1.392801 MPa against 1.32 MPa. Reducing both walls gives the largest tool
displacement, 62.374 µm against 60 µm. The 4/3 mm pair meets both limits and
the torque ratings at all four sampled geometry endpoints.

Each finding lists the affected endpoints and retains the largest excess in
native units for that check and location. An `over_limit` finding compares a
mechanical demand with its allowance. An `unassessed` finding compares model
applicability quantities. For the Euler column these are the minimum required
and actual slenderness. For a plate these are the predicted elastic critical
stress and material proportional limit. Such findings require another model or
evidence before the design qualifies. A null mass difference means that the
catalog contained no qualifying design.

### Exporting selected tube stock and the simulation assembly

```sh
python -m projects.manipulator.wall_sizing --upper-walls-m .003 .004 --forearm-walls-m .003 \
  --wall-undersize-m .0002 .0002 --stress-limit-pa 1320000 --tool-limit-m .000060 \
  --limits-nm 10 32 21 5 8 5 --target-kg 3 --tool-mass-kg .5 --tool-com-m .08 .04 0 \
  --export-selected output/arm-4-3 > wall-selection.json
```

This example selects 4 mm upper-arm and 3 mm forearm stock. The export directory
must be new. STEP export uses the optional CAD kernel in `requirements-cad.txt`.
Open `upper_arm.step` and `forearm.step` for the two nominal hollow rectangular
solids in millimetres. The solids represent unmachined stock. The manufacturing
undersize enters the selection calculations. Drawings for machining, interface
features and tolerance inspection are separate deliverables.

Load `arm.urdf` for the six-link kinematic tree. Its link masses and inertias use
the same nominal sections. Visual and collision elements use outer boxes. The
six moving links sum to 1.950297 kg. The fixed base has a placeholder inertia.
Tool and payload are external loads in the selection calculation. The export
records material, density, dimensions, individual tube masses and STEP volumes in
`manifest.json`, with lengths in metres and volumes in cubic metres.

The selected STEP solids use the URDF link frame. The root face is at x = 0,
stock extends along +x, and the height and width run along y and z. After
writing the STEP and URDF, the exporter reloads both files. OpenCascade volume
integration gives the STEP mass, link-frame mass center and six independent
centroidal inertia entries. Each must agree with the corresponding URDF field
before the export directory is published. The readback appears under
`parts.<link>.step_readback` in the manifest. For the example above:

| Link | Mass center x (mm) | Ixx (kg·m²) | Iyy (kg·m²) | Izz (kg·m²) |
| --- | ---: | ---: | ---: | ---: |
| Upper arm | 96.51923 | 0.000793191 | 0.001997518 | 0.002175975 |
| Forearm | 82.73077 | 0.000328167 | 0.000810834 | 0.000896151 |

The measured transverse center coordinates and off-diagonal inertia terms are
zero to numerical precision. The mass integral assumes uniform material density.

### Exporting the selected arm at a joint pose

Add `--export-pose-rad .3 .4 -.8 .2 .5 -.3` to the wall selection command above,
using a new export directory. Angles are in radians, in J1 through J6 order.
The option adds `posed_arm.step`, a six-solid compound of the nominal hollow
link stock in the base coordinate frame. The chosen pose must satisfy every
joint travel limit. Add `--qualify-export-pose` to include these angles in
the static catalog selection.

For the 4/3 mm example the measured upper-arm center is (84.930, 187.586,
−26.272) mm and the forearm center is (242.656, 192.956, −75.062) mm. The
kinematic tool point is (543.286, 144.047, −152.006) mm. The exporter reads the
assembly STEP back and matches all six solids to their expected world-frame
mass, center and rotated centroidal inertia. The manifest records the joint
angles, measured centers and calculated tool point. The compound contains the
link stock only. Actuators, fitted hardware and payload require their own solids.

#### Qualifying the pose supplied to CAD

Append both flags in the same invocation of the wall selector:

```sh
--export-pose-rad .3 .4 -.8 .2 .5 -.3 --qualify-export-pose
```

The selector keeps its default extended and bent poses, or the named poses in
`--waypoints`, and adds the export pose before ranking candidate gauges. A pose
already present with identical angles retains its name. When no pair qualifies,
the CLI returns a nonzero exit code, prints the catalog findings and leaves the
bundle unpublished.

Read `posed_assembly.qualification` in the manifest. A `geometry_only` pose
received a joint-travel check and geometric readback. A `qualified_static`
pose also participated in selection. Its `scope` identifies payload, tool,
ratings, margin, displacement model and enabled allowables. The endpoint rows
come from replaying the selected gauges at that single pose, including all six
joint torque requirements. In the 4/3 mm example the nominal root stress is
1.160425 MPa, nominal displacement is 45.713 µm and required shoulder torque
is 29.610 N·m. With both walls reduced, displacement reaches 47.991 µm. These
values apply to static gravity at the stated pose and the specified discrete
manufacturing conditions.

#### Non-adjacent stock clearance at the exported pose

Every posed export measures the ten non-adjacent pairs in the re-imported
six-link assembly. `posed_assembly.stock_clearance` records the minimum distance,
all closest link pairs within 10 nm of that minimum, and the world coordinates
of one nearest point on each member of each pair. Distances and coordinates are
in metres. OpenCascade measures the hollow solids, including their cavities.
For pairs within the 10 nm contact tolerance, a Boolean intersection distinguishes
`overlap` (common volume above 10⁻¹⁵ m³) from `within_contact_tolerance`.

At the 4/3 mm example pose the smallest gap is 68.51436 mm between the wrist
roll body and tool flange. Changing `--export-pose-rad` to
`0 -1.4 -2.2 0 0 0` brings the base column and forearm into overlap:
their common volume is 950.696 mm³ and their clearance is zero. Clearance is
an observation in the manifest, separate from static load qualification. These
measurements cover nominal, rigid stock at one pose. Neighboring joint
interfaces, motors, fasteners, tooling, cables, elastic deflection and swept
motion between poses are outside the measured geometry.

To use the CAD measurement as an export acceptance criterion, add
`--min-stock-clearance-m .060` to the posed export command. Every measured pair
must be separated and have a gap at least as large as the requested value.
At the example pose, a 60 mm requirement leaves 8.51436 mm spare. A 70 mm
requirement rejects two pairs: wrist roll body / tool flange and forearm /
wrist pitch body. The minimum gap misses the target by 1.48564 mm. Even a zero
requirement rejects contact within the model tolerance and positive-volume
overlap. Omitting the flag keeps clearance observational.

The selector ranks tubes with the configured static checks. The CAD criterion
then applies to the selected nominal design at the export pose. On rejection
the CLI exits with code 2 and prints `export_clearance_acceptance` in its JSON
report, with failed pairs, witness points and overlap volumes. The bundle stays
unpublished. On success the same assessment is available in the manifest under
`posed_assembly.stock_clearance.acceptance`.

#### Sampling clearance along a joint-space segment

```sh
python -m projects.manipulator.wall_sizing --upper-walls-m .004 --forearm-walls-m .003 \
  --stress-limit-pa 1e8 --tool-limit-m .1 --limits-nm 100 100 100 100 100 100 \
  --export-selected output/sampled-arm --clearance-from-rad 0 -2.8 -2.2 0 0 0 \
  --export-pose-rad 0 1.4 -2.2 0 0 0 --clearance-samples 3 --min-stock-clearance-m .05
```

The selector evaluates 2 to 17 equally spaced joint configurations, including
both endpoints. Each intermediate pose is assembled, exported and read back
before computing non-adjacent solid distances. The reported fractions describe
linear interpolation of the supplied joint angles in radians. The exported
assembly represents the final pose.

In this example both endpoints have 79.063 mm of clearance. At the midpoint
(J2 = −0.7 rad), the base column and forearm intersect with a common volume of
8098.83 mm³. Three samples reject the requested 50 mm clearance, while two
samples accept the same segment. A passing sample set applies only to the
listed configurations. A continuous swept-volume guarantee would require a
bound on motion between samples or a continuous collision algorithm.

Without a required clearance the manifest retains the observations under
`posed_assembly.sampled_stock_clearance`. With a required clearance, any
failing sample prevents publication and the JSON output includes each failed
sample, joint angles, witness points and the minimum gap at every sample.
`--qualify-export-pose` applies static loads to the export pose. To check loads
at other configurations, include those angles in the selection waypoints.

#### Selecting wall stock for the sampled segment under gravity

`--qualify-clearance-samples` adds every CAD sample to the wall selector before
it ranks the gauges. It retains the existing selection waypoints, reuses names
for identical configurations and also qualifies the final export pose. Stresses
and tool displacements appear for each sample and each configured manufacturing
endpoint under `posed_assembly.qualification.sampled_segment`. The enclosing
qualification scope supplies the payload, tool offset, limits and model.
All enabled static criteria enter the selection. This samples a succession of
static configurations under gravity. Acceleration and continuous-path extrema
need separate analysis.

```sh
printf '%s\n' '{"start":[0,-1,0,0,0,0]}' > stock-poses.json
python -m projects.manipulator.wall_sizing --upper-walls-m .003 .004 --forearm-walls-m .003 \
  --waypoints stock-poses.json --limits-nm 100 100 100 100 100 100 --stress-limit-pa 1280000 \
  --tool-limit-m .000055 --target-kg 3 --tool-mass-kg .5 --tool-com-m .08 .04 0 \
  --clearance-from-rad 0 -1 0 0 0 0 --export-pose-rad 0 1 0 0 0 0 \
  --clearance-samples 3 --qualify-clearance-samples --export-selected output/three-static-samples
```

With two samples the endpoints select 3/3 mm. With three samples the horizontal
midpoint puts the same tubes at 1.311977 MPa root stress and 58.813 µm tool
displacement against limits of 1.28 MPa and 55 µm. The selector then chooses
4/3 mm, bringing the midpoint to 1.179135 MPa and 50.568 µm.

#### Governing actuator torques on the sampled segment

For each actuated joint, `sampled_segment.governing_joint_torques` records the
largest gravity torque magnitude, the required output torque after applying
the configured margin, the supplied rating and the difference (rating minus required), all in
N·m. Each row identifies the sample index, waypoint, joint angles, manufacturing
endpoint and actual tube walls. Equal maxima retain the first sample and first
endpoint in evaluation order. The summary covers the specified segment samples.
Separate selection waypoints outside the segment still participate in catalog
selection.

To reproduce the table, use the three-sample example above with
`--limits-nm 10 32 21 5 8 5 --wall-undersize-m .0001 .0001` and a new export
directory. The 4/3 mm design qualifies with the 1.3 torque margin. The
horizontal midpoint and nominal stock govern all three loaded joints.

| Joint | Required (N·m) | Rating (N·m) | Spare (N·m) |
| --- | ---: | ---: | ---: |
| Shoulder | 31.56329 | 32 | 0.43671 |
| Elbow | 20.49551 | 21 | 0.50449 |
| Wrist pitch | 7.95674 | 8 | 0.04326 |

The remaining three joints have zero modeled gravity torque on this segment.
In folded configurations, opposing gravity moments can make a reduced-wall
endpoint govern. These values describe joint output under static loads;
motor heating, gearbox efficiency and dynamic torque require separate inputs.

#### Payload range imposed by the joint torque ratings

`sampled_segment.torque_only_payload_interval` gives the range of point masses
at the specified payload center that meet all joint output ratings over the sampled poses and
manufacturing endpoints. The tool mass and its local center of mass stay fixed.
For each joint, pose and actual geometry the solver intersects

```
-rating / margin ≤ fixed_gravity_torque + torque_per_kg × payload_kg ≤ rating / margin
```

with nonnegative payload. Signed terms allow the payload to counterbalance the
fixed load, producing a positive minimum payload in some configurations.
Slopes below 10⁻¹² N·m/kg in absolute value are treated as numerical zero.
A null upper bound indicates that the specified gravity cases impose no finite
torque ceiling. Each finite governing joint bound records its sample, joint and
manufacturing endpoint. A zero lower bound imposed by nonnegative mass has no
joint witness.

In the preceding 4/3 mm example with 0.1 mm manufacturing undersize, 3 kg target
and 0.5 kg tool, the torque-only interval is **0 to 3.021077 kg**. The
horizontal midpoint and nominal geometry reach the wrist pitch rating first.
This leaves **21.077 g** above the requested target. The reported stress and
deflection qualification applies at 3 kg; evaluating a different payload
against those criteria requires another selection run.

#### Joint torque and tool displacement at variable payload

The `torque_and_displacement_payload_interval` beside the torque-only result
also enforces the selected tool translation tolerance. At each sampled pose
and manufacturing endpoint the solver evaluates two signed world-frame vectors:
the deformation under link and fixed tool weight, and the response to a 1 kg
point load at the specified payload center with self-weight suppressed. Linear superposition
gives `d(m) = d_fixed + m × d_unit`. The Euclidean norm must remain within
the displacement tolerance. The solver intersects that interval with the joint
torque bounds and with the intervals from all other sampled cases. The
displacement model follows the selection options for bending, joint springs and
closed-section torsion. A bound identifies the governing constraint, sample and
manufacturing endpoint.

For the three-sample shoulder sweep above, use 100 N·m ratings on all six
joints, 55 µm displacement tolerance, 0.1 mm wall undersize and a new output
directory. On the selected 4/3 mm design the torque-only ceiling is 11.946926 kg.
The combined ceiling is **3.247458 kg**, leaving 247.458 g above the 3 kg
target. At the horizontal midpoint the 3.9/2.9 mm endpoint reaches 55 µm.
Stress, buckling, angular accuracy and dynamic loading require their own
qualification at the changed payload.

#### Payload range with the tube root normal stress limit

`torque_displacement_and_root_stress_payload_interval` also enforces the
configured absolute root normal stress allowable on the upper arm and forearm.
Each manufacturing endpoint uses its actual wall dimensions. At each of the
four outer section corners, axial stress and bending about both axes are added
with their signs intact. The solver bounds the affine stress at each corner
separately and intersects all eight intervals with the torque and displacement
limits. A stress witness records local y/z corner signs, signed stress in Pa,
fixed-load stress in Pa and the coefficient in Pa/kg. Ties retain the first
evaluated witness.

For the preceding 100 N·m, 55 µm example, specify `--stress-limit-pa 1250000`.
The extra criterion reduces the ceiling from 3.247458 kg to **3.119001 kg**.
At the horizontal midpoint, the forearm-reduced endpoint (4.0/2.9 mm walls)
reaches −1.250 MPa at the −y, −z forearm corner. The 3 kg target has 119.001 g
of headroom across these three criteria. Shear, equivalent stress, buckling
and other configured checks still apply at the selected target payload only.

#### Different allowable stresses in tension and compression

Add `--root-tension-limit-pa` or `--root-compression-limit-pa` to impose
additional limits on axial-plus-bending stress. Both arguments are positive
magnitudes or zero. The required symmetric `--stress-limit-pa` remains an
upper bound in both directions. At each corner the effective band runs from
minus the smaller compression limit to plus the smaller tension limit. The
solver applies this band when selecting the tube pair at the target payload
and when computing its variable-payload interval. Stress witnesses identify
the active side and its effective allowable.

In the preceding example keep the symmetric limit at 1.25 MPa and append
`--root-compression-limit-pa 1230000`. The capacity falls from 3.119001 kg
to **3.053922 kg**. The horizontal forearm corner reaches −1.23 MPa with the
4.0/2.9 mm manufacturing endpoint. Tension retains its 1.25 MPa ceiling.
Separate principal-stress checks include torsional shear and appear as
`principal_tension` or `principal_compression` in the target-payload results.
The variable-payload corner assessment covers axial-plus-bending normal stress.

#### Selecting stock for a required payload reserve

```sh
python -m projects.manipulator.wall_sizing --upper-walls-m .003 .004 --forearm-walls-m .003 .004 \
  --stress-limit-pa 1320000 --tool-limit-m .000060 --limits-nm 100 100 100 100 100 100 \
  --target-kg 3 --required-reserve-kg .2 --tool-mass-kg .5 --tool-com-m .08 .04 0
```

A positive reserve requests a second point-load analysis. For every candidate
the selector runs all enabled checks, named poses and manufacturing endpoints
at both 3.0 kg and 3.2 kg, with the same fixed tool. `qualified_by_mass` lists
the pairs that pass both load cases in ascending nominal link mass. Each
candidate records its original target measurements and a separate `reserve_case`.
Tradeoff findings identify which payload produced each rejection. A zero reserve
uses the original single-load selection.

Here the 3/3 mm pair passes at the target but reaches 1.375891 MPa and 61.762 µm
at 3.2 kg, beyond the 1.32 MPa and 60 µm limits. The lightest qualifying pair
is 4/3 mm (1.950297 kg nominal link mass), followed by 4/4 mm (2.043955 kg).
Checking both masses preserves the target requirement when added weight
counterbalances a fixed load. This option checks two discrete loads. The
variable-payload intervals describe only the criteria named in each interval.

#### Adding a link mass budget

Append `--link-mass-budget-kg 1.90` to the 3.0/3.2 kg reserve example above.
The budget applies to the total nominal mass of the six moving links. Tool,
payload, fixed base and unmodelled hardware are outside this figure.
A pair must satisfy both the budget and the load cases; equality at the mass
limit passes.

At 1.90 kg no catalog pair qualifies. The lightest pair that passes the
target and reserve checks is 4/3 mm at 1.950297 kg, so the minimum required
budget increase is **50.297 g**. The 3/3 mm pair fits the mass budget but
fails at 3.2 kg. At 2.00 kg, the 4/3 mm pair qualifies with 49.703 g to spare.
The report's `link_mass_budget` entry identifies the lightest load-qualified
geometry and its shortfall. A zero shortfall means a pair fits; a null shortfall
means no candidate passed the load cases at any budget in this catalog.

#### Link mass versus worst tool displacement

`mass_displacement_frontier` lists load-qualified gauge pairs for which no
other qualifying pair is at least as good in both nominal link mass and worst
tool displacement and strictly better in one. Equal values in both objectives
retain both geometries. The worst displacement covers all specified poses,
manufacturing endpoints, and the target and reserve payloads. Each row records
the load case, payload, endpoint and pose giving the maximum. The frontier
includes over-budget designs and marks them explicitly. The selected design
continues to satisfy the budget.

Use the 3.0/3.2 kg reserve example with `--link-mass-budget-kg 2.0` and
`--wall-undersize-m .0001 .0001`. Two designs remain on the frontier:

| Upper/forearm walls | Moving link mass | Worst displacement | 2 kg budget |
| --- | ---: | ---: | --- |
| 4/3 mm | 1.950297 kg | 54.383 µm | 49.703 g spare |
| 4/4 mm | 2.043955 kg | 49.721 µm | 43.955 g over |

Both maxima occur at the extended pose, at 3.2 kg, with both walls reduced.
Increasing the forearm from 3 to 4 mm adds 93.658 g and reduces worst displacement
by 4.662 µm. Only the 4/3 mm design meets this budget.

#### Selecting the smallest worst-case displacement

Add `--selection-objective min-worst-displacement` to choose the qualifying
pair with the smallest peak tool displacement over the full set of payloads,
poses and wall tolerance endpoints. A tie goes to the lower nominal mass, then
the smaller upper-arm gauge, then the smaller forearm gauge. The default
`min-mass` retains the lightest qualifying design. Both objectives enforce the
same target, reserve and budget checks.

In the preceding example raise the link budget to 2.05 kg. Minimum mass selects
4/3 mm at 1.950297 kg and 54.383 µm. Minimum worst displacement selects 4/4 mm
at 2.043955 kg and 49.721 µm, leaving 6.045 g of mass allowance. At 2.00 kg
both objectives select 4/3 mm. When `--export-selected` is supplied, the CAD
solids, URDF and pose qualification use the chosen pair. The manifest records
the objective and, for a displacement selection, the load case and geometry
responsible for its score.

#### Payload center of mass relative to the tool frame

Use `--payload-com-m X Y Z` on the static payload or wall selector CLI to apply
gravity at a specified payload center of mass. Coordinates are in metres in the
rigid tool frame and rotate with the wrist. `--tool-com-m` independently sets
the center of the fixed tool mass. The default payload center is (0, 0, 0).
The same payload offset applies to target and reserve masses, all static poses
and geometry endpoints, and the unit payload in the variable-mass intervals.
Tool displacement and pointing remain measured at their original reference
locations. Pose qualification records both offsets. The exported STEP and URDF
represent the moving stock; the two point masses are external gravity loads.

```sh
python -m projects.manipulator.wall_sizing --upper-walls-m .003 .004 --forearm-walls-m .003 .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 1320000 --tool-limit-m .000060 \
  --target-kg 3 --payload-com-m .04 0 .02 --tool-mass-kg .5 --tool-com-m .08 .04 0
```

At the tool origin the selector chooses 3/3 mm. With the 3 kg center displaced
40 mm along tool x and 20 mm along z, the same pair reaches 1.375891 MPa and
62.959 µm. The selected 4/3 mm pair reaches 1.267149 MPa and 54.228 µm.
Each run evaluates one explicit payload location. Repeat the calculation for
other plausible locations when studying uncertainty. This static report does
not establish a bound over the positions between them or include payload
rotational inertia during motion.

#### Comparing several possible payload centers

```sh
python -m projects.manipulator.payload_scenarios --upper-walls-m .003 .004 --forearm-walls-m .003 .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 1320000 --tool-limit-m .000060 \
  --target-kg 3 --tool-mass-kg .5 --tool-com-m .08 .04 0 \
  --scenario centered 0 0 0 --scenario forward .04 0 .02
```

The comparison accepts one to eight uniquely named tool-local payload centers
in metres. It runs the same static catalog checks at each location. A gauge
pair qualifies only if it passes every specified location, pose, manufacturing
endpoint, target and optional reserve mass, and meets the mass budget. The
minimum-mass objective chooses the lightest common pair. Use
`--selection-objective min-worst-displacement` to minimize the largest tool
displacement across all those cases.

In the example, both 4/3 and 4/4 mm pass at both centers. The default selects
4/3 mm at 1.950297 kg. Its largest displacement is **54.228 µm** at the
forward center, extended pose and 3 kg target. If the catalog is restricted
to 3/3 mm, no pair qualifies: the forward case exceeds the stress and
displacement limits. A null `selected` and per-candidate `failed_scenarios`
record this outcome. The command produces an analysis report covering the listed
positions. The common-stock CAD export below uses the same named scenarios.

#### Exporting the stock common to all payload locations

Append `--export-selected output/common-stock` to the preceding
`payload_scenarios` command. The comparison selects one nominal gauge pair and
rechecks that exact pair at every named center before publishing its bundle.
The directory contains `upper_arm.step`, `forearm.step`, `arm.urdf` and
`manifest.json`. The existing STEP readback checks compare the nominal tube
masses, centers and inertias with the URDF.

In the centered/forward example, the exported upper-arm wall is 4 mm and
the forearm wall is 3 mm. The nominal moving links weigh 1.950297 kg.
The manifest's `payload_scenario_qualification.cases` records the peaks for
this same geometry: 50.568 µm at the centered payload and 54.228 µm at the
forward payload. `scope` records the poses, tool, limits and selected load
model. Each case includes all specified manufacturing endpoints and the reserve
endpoints when requested. The STEP files and URDF describe nominal stock;
the payloads are external loads in the qualification record.

If no gauge pair passes every location, the export exits with code 2 and
prints the comparison findings without publishing a directory. The destination
must be new. This command exports the stock and kinematic model; a posed STEP
or swept collision assessment requires the separate posed workflow.

#### Structural headroom for the common stock

`selected.structural_margins` identifies the smallest allowable-minus-demand
value for each enabled structural measure, in its native units. The comparison
searches every named payload center, target and reserve load, wall endpoint and
sampled pose. Each measure retains its own witness. Pose qualification and
static actuator ratings continue to use the same load model. Exported common
stock carries these margins under `payload_scenario_qualification`.

To reproduce the margins for 4/3 mm stock, run the two-center example with
`--upper-walls-m .004 --forearm-walls-m .003 --stress-limit-pa 2000000
--tool-limit-m .000080 --required-reserve-kg .2 --wall-undersize-m .0001 .0001`.
Both limits are closest at the extended pose with the forward center and 3.2 kg payload.

| Measure | Governing wall condition | Demand | Allowable | Spare |
| --- | --- | ---: | ---: | ---: |
| Forearm root stress | Forearm reduced | 1.371552 MPa | 2 MPa | 0.628448 MPa |
| Tool displacement | Both reduced | 58.388 µm | 80 µm | 21.612 µm |

Adding `--scenario side 0 0 .08 --torsional-shear-limit-pa 10000000` makes
the lateral center govern shear at 0.136959 MPa while the forward center
continues to govern root stress and displacement. Optional angular, standoff,
shear, equivalent stress and directional stress checks use their configured limits. Column compression compares factored load
with modeled capacity in newtons; root plate compression uses pascals. These
buckling margins require an applicable compressed member or face. A wholly
unloaded check has no governing compression margin. Each spare applies to its
reported quantity and does not represent additional payload in kilograms.

#### Signed joint holding torque across payload locations

`selected.holding_torque_envelope` reports the minimum and maximum signed
actuator holding torque (N·m) over all named payload centers, poses, target
and reserve loads, and manufacturing endpoints. Each extreme retains its own
witness. `required_nm` is the absolute peak multiplied by the configured
torque margin; `spare_nm` is the joint output rating minus that requirement.
Signs follow the positive joint axes in the URDF. Static gravity loads are
included. Drive friction, commanded accelerations and thermal limits require
separate checks. The CAD manifest stores the same envelope under
`payload_scenario_qualification`.

For the 4/3 mm example use 3.0/3.2 kg payloads, 0.1 mm wall undersize,
`--scenario forward .04 0 .02 --scenario side 0 0 -.08` and
`--limits-nm 10 40 30 10 15 10`, with the preceding 2 MPa/80 µm allowances.

| Actuator | Signed minimum (N·m) | Signed maximum (N·m) | Required at 1.3 margin (N·m) | Spare (N·m) |
| --- | ---: | ---: | ---: | ---: |
| Shoulder | 22.02317 | 26.71150 | 34.72496 | 5.27504 |
| Wrist roll | −0.62763 | 2.51050 | 3.26365 | 6.73635 |

The forward payload governs the shoulder. The lateral payload reverses the
wrist roll holding direction and gives its largest magnitude. Both absolute
peaks occur at 3.2 kg, nominal stock, in the extended pose.

#### Motor shaft demand for an actively held joint

Append `--static-drive j2_shoulder 50 .80 --static-drive j4_wrist_roll -20 .75`
to the preceding two-center torque example. Each entry supplies the signed
motor-to-joint reduction in revolutions per revolution and an assumed
blocked-output torque transmission factor. A negative ratio reverses the
positive motor and joint directions. For each modeled drive,

```
motor holding torque = signed joint holding torque / (signed ratio × static torque factor)
```

The power efficiency ratio is undefined at standstill because both mechanical
shaft powers are zero. Supply a factor supported by blocked-output
measurements or gearhead-specific guidance. The example factors are assumptions
for a design comparison. The model applies the same factor to both signs of
active torque and credits no passive holding by a brake or self-locking drive.
[maxon describes its blocked-state torque approximation](https://support.maxongroup.com/hc/en-us/articles/360006034594-Gearhead-efficiency-at-blocked-state).

| Drive | Motor holding range (N·m) | Required with 1.3 margin (N·m) |
| --- | ---: | ---: |
| Shoulder, +50:1, factor 0.80 | +0.55058 to +0.66779 | 0.86812 |
| Wrist roll, −20:1, factor 0.75 | −0.16737 to +0.04184 | 0.21758 |

`motor_holding_torque_envelope` records the assumed conversion and governing
load cases in the report and common-stock manifest. It covers only the drives
specified. Joint output ratings remain independent design constraints. Dynamic torque, electrical losses and brake
capacity are outside this calculation.

#### Continuous standstill torque as a stock selection constraint

Supply a continuous zero-speed motor rating in N·m for each drive to be
screened. Use the available torque under the specified cooling and current
conditions. The common-stock search accepts equality and compares the rating
against the largest absolute motor holding demand after applying the joint
torque margin once. Each rejected scenario records the joint, required torque,
rating, signed spare torque, and the governing pose, wall condition and payload.

```sh
python -m projects.manipulator.payload_scenarios --upper-walls-m .003 .004 --forearm-walls-m .003 .004 \
  --limits-nm 10 40 30 10 15 10 --stress-limit-pa 2000000 --tool-limit-m .000080 \
  --target-kg 3 --required-reserve-kg .2 --tool-mass-kg .5 --tool-com-m .08 .04 0 \
  --wall-undersize-m .0001 .0001 --scenario forward .04 0 .02 --scenario side 0 0 -.08 \
  --selection-objective min-worst-displacement --static-drive j2_shoulder 50 .80 \
  --motor-standstill-rating-nm j2_shoulder .87
```

| Shoulder motor rating (N·m) | Feasible pairs | Selected upper / forearm wall (mm) | Required motor torque (N·m) |
| --- | ---: | --- | ---: |
| Unspecified | 4 | 4 / 4 | 0.876356 |
| 0.87 | 2 | 4 / 3 | 0.868124 |
| 0.80 | 0 | — | — |

At 0.87 N·m, the 4/4 mm design exceeds the rating by 0.006356 N·m at
nominal wall thickness in the extended pose with the forward 3.2 kg load.
The selected 4/3 mm design has 0.001876 N·m of modeled headroom.

#### Reduction ratio required by each stock pair

Each candidate's `minimum_reductions` gives the required joint torque after
margin, the load case that governs it and the minimum motor-to-joint reduction
magnitude for each rated drive. With continuous standstill rating (M), blocked
torque factor (f), and peak required joint torque (Q), the magnitude is at
least `max(1, Q / (M × f))`. Ratios round upward for reuse in the drive
calculation. A null magnitude means the bound exceeds the representable range.
Either gear direction gives the same magnitude. Keep the physical direction
when entering a signed ratio.

In the preceding 0.87 N·m shoulder example, the 4/4 mm stock requires
35.054227 N·m at the joint. Its minimum reduction magnitude is 50.365269
(rounded upward here to six decimals). Change `--static-drive j2_shoulder 50 .80`
to `--static-drive j2_shoulder 51 .80` and repeat the command. All four stock
pairs now qualify, and the displacement objective selects 4/4 mm. Its required
motor torque falls to 0.859172 N·m. At equal output speed the motor must turn
2% faster at 51:1 than at 50:1. The example holds the blocked torque factor
fixed; a different gearhead requires its own factor and speed rating.

#### Kinematic speed limit on reduction ratio

Add `--drive-speed-rad-s j2_shoulder 2 101` to the 0.87 N·m example to
require 2 rad/s joint output with a 101 rad/s motor speed ceiling. Shaft
speed scales with the absolute reduction. The resulting upper bound is
101 / 2 = 50.5. A gear transmission factor applies only to the torque check.
The 4/4 mm candidate's viable ratio interval runs from 50.36526812315391
through 50.5, inclusive. Run the command with each shoulder ratio below.

| Ratio | Required motor speed (rad/s) | 4/4 mm outcome | Common-stock result |
| ---: | ---: | --- | --- |
| 50 | 100 | Exceeds standstill torque | 4/3 mm selected |
| 50.5 | 101 | Passes both checks | 4/4 mm selected |
| 51 | 102 | Exceeds motor speed | No stock qualifies |

A 100 rad/s speed ceiling reduces the upper bound to 50 and closes the
interval for 4/4 mm stock. The candidate report records the interval and
lists speed failures for the configured ratio. Its torque witnesses remain
associated with the individual load scenarios. A zero required output speed
leaves the upper bound open. Speed screening also works without a supplied
motor torque rating, in which case the lower bound is the modeled 1:1 floor.

These calculations test holding torque at rest and kinematic speed as separate
requirements. Evaluating torque available at operating speed requires the
motor torque–speed curve and the moving load.

#### Discrete gearbox options for one joint

Gearboxes near the same ratio can have different blocked torque transmission
factors. To compare up to eight named options, supply each signed ratio and
its own factor. The motor ratings, sampled poses, payload centers and catalog
of tube wall thicknesses are common to all options. The command lists each
option that has at least one qualifying stock pair, together with the stock
selected under the specified objective.

```sh
python -m projects.manipulator.gearbox_catalog --joint j2_shoulder \
  --gearbox A 50 .80 --gearbox B -50 .82 --gearbox C 51 .82 \
  --motor-rating-nm .87 --joint-speed-rad-s 2 --motor-limit-rad-s 101 \
  --upper-walls-m .004 --forearm-walls-m .004 --limits-nm 10 40 30 10 15 10 \
  --stress-limit-pa 2000000 --tool-limit-m .000080 --target-kg 3 --required-reserve-kg .2 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --scenario forward .04 0 .02 --scenario side 0 0 -.08
```

| Option | Signed ratio | Blocked factor | Motor holding demand (N·m) | Motor speed (rad/s) | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| A | +50 | 0.80 | 0.87636 | 100 | Holding overload |
| B | −50 | 0.82 | 0.85498 | 100 | Pass |
| C | +51 | 0.82 | 0.83822 | 102 | Speed overload |

The same 35.05423 N·m joint demand governs all three options in the extended
pose, forward payload center, at 3.2 kg. The sign on B reverses the motor
direction. Gearbox factors and ratings in this example are illustrative.
The comparison assumes identical installed mass properties; a heavier gearbox
requires an updated arm load model. Output bearing loads and the motor's operating torque–speed curve require
separate checks. The next example includes an output shaft holding rating.

#### Gearbox output shaft holding limit

Use a continuous holding torque rating specified at the gearbox output shaft
for the intended duty. The selector compares that rating directly to the
joint's largest absolute gravity holding torque after the configured margin.
Each stock pair records the output shaft demand, spare torque and governing
load case independently of its motor shaft demand.

```sh
python -m projects.manipulator.gearbox_catalog --joint j2_shoulder \
  --gearbox B -50 .82 --gearbox-output-rating-nm B 34.8 \
  --motor-rating-nm .87 --joint-speed-rad-s 2 --motor-limit-rad-s 101 \
  --upper-walls-m .003 .004 --forearm-walls-m .003 .004 --limits-nm 10 40 30 10 15 10 \
  --stress-limit-pa 2000000 --tool-limit-m .000080 --target-kg 3 --required-reserve-kg .2 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --scenario forward .04 0 .02 --scenario side 0 0 -.08 \
  --selection-objective min-worst-displacement
```

Without the 34.8 N·m output ceiling, all four stock pairs qualify and the
displacement objective selects 4/4 mm. Its 35.05423 N·m output demand exceeds
the new ceiling by 0.25423 N·m even though the motor passes at 0.85498 N·m.
Two stock pairs remain. The selector chooses 4/3 mm at 34.72496 N·m output,
with 0.07504 N·m spare. The extended pose with the forward 3.2 kg load governs.
This check assumes the same output torque rating for both holding directions.

#### Direction-dependent gearbox output holding ratings

If the two output directions have different holding capacities, supply both
as nonnegative magnitudes in N·m. Positive and negative follow the modeled
joint axis. Confirm that the manufacturer's output direction is mapped to
that axis in the installed configuration. A reversing gear changes the motor
shaft sign. The output convention follows the joint axis for either gear direction.

```sh
python -m projects.manipulator.gearbox_catalog --joint j4_wrist_roll \
  --gearbox A -20 .75 --gearbox B -20 .75 --gearbox C -20 .75 \
  --gearbox-directional-rating-nm A 3.3 .82 --gearbox-directional-rating-nm B 3.2 .82 \
  --gearbox-directional-rating-nm C 3.3 .80 --motor-rating-nm .87 --joint-speed-rad-s 2 --motor-limit-rad-s 101 \
  --upper-walls-m .004 --forearm-walls-m .004 --limits-nm 10 40 30 10 15 10 \
  --stress-limit-pa 2000000 --tool-limit-m .000080 --target-kg 3 --required-reserve-kg .2 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --scenario forward .04 0 .02 --scenario side 0 0 -.08
```

The 3.2 kg side payload produces +2.51050 N·m and the forward payload
produces −0.62763 N·m on the wrist roll output. The required magnitudes with
the 1.3 margin are 3.26365 and 0.81591 N·m. A passes both directions.
B exceeds its positive rating by 0.06365 N·m. C exceeds its negative rating
by 0.01591 N·m. Each directional result includes its governing scenario and
pose. A direction carrying no torque has zero demand and no load witness.
A symmetric output rating, if supplied as well, remains an independent limit.

#### Gearbox backlash and tool-point error

A gearbox free-play specification can be screened as a geometric positioning
error at the tool-frame origin. Specify the **full output angular span** in
radians and the allowable distance from the **center of the play** in metres.
For full span β, each flank is β/2 from center. For a tool point at perpendicular
distance r from the joint axis, its maximum displacement from center is the
exact chord `2 r sin(β/4)`. The largest radius over the supplied poses governs.

```sh
python -m projects.manipulator.gearbox_catalog --joint j2_shoulder \
  --gearbox fine 50 .82 --gearbox loose 50 .82 \
  --gearbox-backlash fine .001 .0005 --gearbox-backlash loose .002 .0005 \
  --motor-rating-nm .87 --joint-speed-rad-s 2 --motor-limit-rad-s 101 \
  --upper-walls-m .004 --forearm-walls-m .004 --limits-nm 10 40 30 10 15 10 \
  --stress-limit-pa 2000000 --tool-limit-m .000080 --target-kg 3 --required-reserve-kg .2 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --scenario forward .04 0 .02 --scenario side 0 0 -.08
```

At full extension the tool origin is 0.600 m from the shoulder axis. A
1 mrad span gives 0.300 mm from center and passes the 0.500 mm allowance.
A 2 mrad span gives 0.600 mm and fails. The tool origin lies on the final tool
roll axis, so play at that joint changes orientation with zero translation at
that point. The geometric screen holds other joints fixed, assumes rigid
links and gives no credit for mechanical stops. A reversal measured from one
flank to the other has a different reference. Elastic tool deflection remains
a separate design constraint.

#### Backlash at an offset tool center point

Set `--backlash-tcp-m X Y Z` to evaluate a rigidly attached tool center point
(TCP), expressed in metres from the tool-frame origin along the tool's local
axes. Each sampled configuration transforms the point before evaluating its
radius about the specified joint. The default is the tool-frame origin.
This point serves only as the positioning target. Tool and payload centers
of mass remain separate inputs to the gravity model.

```sh
python -m projects.manipulator.gearbox_catalog --joint j6_tool_roll \
  --gearbox E -20 .75 --gearbox-backlash E .010 .00015 --backlash-tcp-m 0 .04 0 \
  --motor-rating-nm .87 --joint-speed-rad-s 2 --motor-limit-rad-s 101 \
  --upper-walls-m .004 --forearm-walls-m .004 --limits-nm 10 40 30 10 15 10 \
  --stress-limit-pa 2000000 --tool-limit-m .000080 --target-kg 3 --required-reserve-kg .2 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --scenario forward .04 0 .02 --scenario side 0 0 -.08
```

The final roll axis passes through the tool origin. With a 10 mrad full span,
the origin has zero translation and passes the 0.150 mm allowance. Placing
the TCP 40 mm along local y gives a centered error of **0.200 mm**, exceeding
the same allowance by **0.050 mm**. Removing the TCP option reproduces the
origin result for the same drive and loads.

#### Directional pointing error from gearbox backlash

Use `--gearbox-pointing NAME FULL_SPAN_RAD UX UY UZ MAX_ERROR_RAD` to check
the centered angular displacement of a tool-local direction. The program
normalizes the direction and finds the governing sampled pose. If α is the
angle from the joint axis to the tool direction and β is the total output
free play, the maximum centered pointing error is
`2 asin(|sin α| sin(β/4))`. A rotation about the chosen tool direction
preserves its pointing even when the tool frame rolls.

```sh
python -m projects.manipulator.gearbox_catalog --joint j6_tool_roll \
  --gearbox axial -20 .75 --gearbox radial -20 .75 \
  --gearbox-pointing axial .010 1 0 0 .003 --gearbox-pointing radial .010 0 1 0 .003 \
  --motor-rating-nm .87 --joint-speed-rad-s 2 --motor-limit-rad-s 101 \
  --upper-walls-m .004 --forearm-walls-m .004 --limits-nm 10 40 30 10 15 10 \
  --stress-limit-pa 2000000 --tool-limit-m .000080 --target-kg 3 --required-reserve-kg .2 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --scenario forward .04 0 .02 --scenario side 0 0 -.08
```

The two options model the same drive under different tool-axis requirements.
At 10 mrad full play, local x is coaxial with final roll and retains its
direction. Local y is transverse and changes by 5 mrad, exceeding the 3 mrad
allowance by 2 mrad. To assess TCP position as well, supply
`--gearbox-backlash` with the same full span. Both checks must pass, and each
records its own governing pose.

#### Sizing the allowable output backlash from tool tolerances

Each backlash report gives `allowable_backlash.max_full_span_rad`, the largest
total angular play consistent with the configured tolerances over the sampled
poses. For radius r and position tolerance d, invert the chord as
`4 asin(min(1, d/(2r)))`. For pointing tolerance θ and transverse direction
component s, the bound is `4 asin(min(1, sin(θ/2)/s))`. A zero radius or
transverse component imposes no restriction for its corresponding check.
Results are capped at the model domain of one full turn. The smaller of the
two bounds governs, and the report retains a pose witness for each.

```sh
python -m projects.manipulator.gearbox_catalog --joint j6_tool_roll --gearbox E -20 .75 \
  --gearbox-backlash E .010 .00015 --backlash-tcp-m 0 .04 0 --gearbox-pointing E .010 0 1 0 .003 \
  --motor-rating-nm .87 --joint-speed-rad-s 2 --motor-limit-rad-s 101 \
  --upper-walls-m .004 --forearm-walls-m .004 --limits-nm 10 40 30 10 15 10 \
  --stress-limit-pa 2000000 --tool-limit-m .000080 --target-kg 3 --required-reserve-kg .2 \
  --tool-mass-kg .5 --tool-com-m .08 .04 0 --scenario forward .04 0 .02 --scenario side 0 0 -.08
```

The 40 mm eccentric TCP and 0.150 mm position tolerance permit **7.500004 mrad**
of full backlash. The transverse tool direction and 3 mrad pointing tolerance
permit **6.000 mrad**. The 10 mrad gearbox exceeds the combined limit by
4 mrad. Set both full-span arguments to `.006` to reproduce a passing design
with 0.120 mm centered position error and 3 mrad centered pointing error.

#### Simultaneous backlash at up to three joints

```sh
python -m projects.manipulator.backlash_sweep --joint-backlash j2_shoulder .002 \
  --joint-backlash j3_elbow .002 --allowable-m .0007
```

The shoulder and elbow each have 2 mrad of total output play, centered on the
commanded angle. At full extension their individual tool-origin displacements
are 0.600000 and 0.406962 mm, both within the 0.700 mm allowance. With both
joints displaced by −1 mrad, the observed displacement is **1.00696138 mm**.
The result records both the commanded and perturbed joint angles and the two
world TCP positions. Use `--tcp-m X Y Z` for a point fixed in the tool frame.
The default checks the extended and bent poses. `--waypoints FILE` and
`--interior-samples N` select alternate sampled configurations.

At each pose the program evaluates all distinct flank combinations (at most
eight). A corner exceeding the allowance demonstrates failure. An interior
combination can produce a larger error than every corner. A separate bound
covers the continuous backlash intervals **at each sampled pose**: conceptually
apply the joint offsets one at a time in serial-chain order from base to tool.
Every earlier joint rotates the later joint axis and TCP together, preserving
their relative radius. Each step is at most that joint's individual maximum
centered chord. The sum of those chords bounds the net TCP displacement by
the triangle inequality. The report takes the largest sum over the sampled
poses, 1.00696150 mm here.

`bounded_within_limit` means the bound meets the allowance at every sampled
pose. `observed_exceedance` records an explicit failing corner.
`inconclusive` means the observed corners meet the allowance while the bound
exceeds it. The calculation assumes rigid links, independent angular intervals
and no reduction of play by mechanical stops. Distances use floating-point FK. Qualification between commanded poses
requires separate analysis.

#### Refining inconclusive simultaneous-play intervals

Add `--max-splits N` to allocate up to 1024 binary subdivisions across all
sampled poses. The default is zero. The program takes the cell with the
largest remaining upper bound, bisects its widest angular interval and checks
both child centers by forward kinematics. Every displacement is measured from
the original commanded TCP. For each child the new upper bound is the smaller
of the parent bound and the sum of the center displacement and the child’s
individual joint chords. The maximum bound among **all remaining cells** covers
the original play intervals at every sampled pose.

The following deliberately large spans expose an interior failure that the
flank combinations miss. The example uses synthetic joint play and excludes mechanical stops.

```sh
python -m projects.manipulator.backlash_sweep --joint-backlash j2_shoulder 6.283185307179586 \
  --joint-backlash j3_elbow 6.283185307179586 --allowable-m .7 --max-splits 1
```

The largest original corner displacement is 0.386077 m. The first split finds
**0.848528 m** at the extended pose with shoulder offset −π/2 and elbow offset
zero. This exceeds the 0.7 m allowance. Under a 1.6 m allowance, one split
leaves the result inconclusive. Running with `--allowable-m 1.6 --max-splits 40`
bounds the continuous play at both sampled poses within **1.585968 m** after
28 splits. `subdivision.observed_max` records the strongest observed witness,
and `subdivision.continuous_upper_bound_m` reports the refined bound. The
original corner result remains available.

For a milliradian-scale example, run the command below. Both the shoulder
and wrist roll have 2 mrad of total play, and the TCP is 40 mm off-axis.
The original 0.658745 mm upper bound leaves the 0.630 mm limit unresolved.
Six splits tighten the bound to 0.622001 mm across both default poses.

```sh
python -m projects.manipulator.backlash_sweep --joint-backlash j2_shoulder .002 \
  --joint-backlash j4_wrist_roll .002 --tcp-m 0 .04 0 --allowable-m .00063 --max-splits 40
```

#### Joint backlash allocation at fixed proportions

Supply `--size-scale-up-to S` to find a common multiplier for the specified
full output spans. The search is bounded by S and by the model limit of one
turn per joint. At each sampled pose it tests the sum of the individual
chords with scaled angles. These sums are monotone on the modeled domain, so
a bounded search yields the largest floating-point multiplier meeting the
chord bound. This is a sufficient allocation. A larger allocation can still
meet the physical tolerance because joint displacement vectors can cancel.
The forward verdict at the input spans and the inverse design result are
reported separately.

```sh
python -m projects.manipulator.backlash_sweep --joint-backlash j2_shoulder .002 \
  --joint-backlash j3_elbow .001 --allowable-m .0007 --size-scale-up-to 2

python -m projects.manipulator.backlash_sweep --joint-backlash j2_shoulder .0017424188474431657 \
  --joint-backlash j3_elbow .0008712094237215828 --allowable-m .0007
```

The shoulder and elbow retain their 2:1 play allocation. The limiting sampled
pose is full extension at scale **0.8712094237215828**. Replaying the scaled
spans produces a 0.700000 mm upper bound and a 0.699999972 mm observed
corner displacement. A zero reference span stays zero at every multiplier.
When every span is zero, the reported scale is the requested search ceiling.
These bounds cover the continuous play intervals at the sampled poses.

#### Elastic shortening and extension of thin arm tubes

An upright arm carries gravity mainly as an axial load. The existing bending
response can approach zero there while the tubes still shorten. Pass
`--beam-axial-limit-m` to compare the tool-origin displacement from bending
and axial strain for the baseline and candidate sections.

For each tube, N at the distal end is the signed axial component of all
downstream gravity forces. N at the root also includes the tube's own weight.
The local elastic length change is
`ΔL = (N_root + N_distal) L / (2 E A)` for uniform stock under gravity.
Compression gives a negative length change. Each member translates its
downstream tool point along its local axis. The check rotates these vectors
into world coordinates, adds the existing bending displacement, and takes
the norm at each pose. The result gives each tube's forces and length change.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"up":[0,1.5707963267948966,0,0,0,0],"down":[0,-1.5707963267948966,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload --limits-nm 100 100 100 100 100 100 --target-kg 3 \
  --waypoints "$pose_file" --compare-section upper_arm .08 .06 .002 \
  --compare-section forearm .07 .05 .002 --beam-axial-limit-m .0000003
rm "$pose_file"
```

For this illustrative 0.300 µm allowance, the original 4 mm walls pass at
**0.19844 µm**. With 2 mm walls the two tubes shorten by **0.18733 µm** and
**0.17612 µm** in the upright pose. The combined tool displacement is
**0.36345 µm** and exceeds the allowance. In the downward pose each tube
extends, with the tool displacement again directed along gravity. Tube
self-weight is recomputed after the section change. This linear, rigid-joint
comparison covers axial strain and bending of the two tubes. Joint compliance,
tube twist, local buckling and transverse shear deformation have separate
physical effects.

#### Selecting tube walls with an axial and bending displacement ceiling

The wall catalog accepts the same `--beam-axial-limit-m` argument. It applies
the beam-only displacement check to every configured pose, target and reserve
payload, and discrete manufacturing endpoint before ranking the stock. Each
candidate's `governing_beam_axial` records the greatest demand and its actual
wall thicknesses. This additional ceiling is independent of the existing
tool-displacement constraint, which can include configured joint springs.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"up":[0,1.5707963267948966,0,0,0,0],"down":[0,-1.5707963267948966,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .002 .004 --forearm-walls-m .002 .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 2000000 --tool-limit-m .0001 \
  --waypoints "$pose_file" --target-kg 3 --required-reserve-kg .5 --wall-undersize-m .0001 .0001 \
  --beam-axial-limit-m .00000034
rm "$pose_file"
```

Without the added ceiling the minimum-mass design has 2/2 mm walls. For the
0.340 µm ceiling the lightest qualifying pair is **4 mm upper arm / 2 mm
forearm**. Its largest displacement is **0.326035 µm** at the 3.5 kg reserve
load and 3.9/1.9 mm actual walls. The upright and downward poses tie in
magnitude. The first sampled pose, upright, is recorded. The 2/4 mm pair
passes the target payload and the nominal reserve case but reaches
**0.341186 µm** with both walls undersize at reserve load.

#### Payload interval with axial strain and bending at the tool origin

Add `--beam-axial-capacity` alongside `--beam-axial-limit-m` to solve for
the interval of nonnegative added payload masses satisfying both the
displacement ceiling and the specified static joint torque limits. The
unloaded vector includes link self-weight and the fixed tool. A second
load case applies one kilogram at the stated payload center with no other
weight. At each pose the solver intersects
`‖unloaded displacement + payload mass × unit displacement‖ ≤ allowance`
with the current interval. Signed vectors preserve cancellation, including
cases where a positive payload relieves initial bending.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"up":[0,1.5707963267948966,0,0,0,0],"down":[0,-1.5707963267948966,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload --limits-nm 100 100 100 100 100 100 --target-kg 3 \
  --waypoints "$pose_file" --compare-section upper_arm .08 .06 .002 --compare-section forearm .07 .05 .002 \
  --beam-axial-limit-m .0000003 --beam-axial-capacity
rm "$pose_file"
```

For the 0.300 µm ceiling, the 4 mm baseline walls admit **0 to 4.972704 kg**.
The 2 mm walls admit **0 to 2.363392 kg**. Displacement governs both upper
limits. A separate regression uses a horizontal arm and a payload center
0.6 m behind its tool origin: zero added mass exceeds the 1 µm ceiling, but
masses from 0.833899 to 1.259470 kg satisfy it by counteracting self-weight
bending. These intervals apply to the sampled poses under static gravity with
rigid joints. Stress, buckling, drive dynamics, joint flexibility and tube
torsion require their corresponding checks.

#### Payload interval common to the specified manufacturing endpoints

Add `--beam-axial-capacity` to the wall selector to compute one payload
interval for each stock pair. For each actual wall combination it intersects
the sampled torque and axial-plus-bending tool displacement limits. The
largest lower endpoint and smallest upper endpoint determine the common
interval. Each bound retains its own wall dimensions, pose and governing
constraint. Target and target-plus-reserve membership use that same interval.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .004 --forearm-walls-m .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 100000000 --tool-limit-m .001 \
  --waypoints "$pose_file" --payload-com-m -.6 0 0 --target-kg 1 --required-reserve-kg .1 \
  --wall-undersize-m .0004 .0004 --beam-axial-limit-m .000001 --beam-axial-capacity
rm "$pose_file"
```

With 4 mm nominal walls and a 1 µm displacement allowance, the four discrete
stock conditions admit a common payload of **0.877852 to 1.181899 kg**.
The 3.6/4 mm condition sets the lower limit, and the 4/3.6 mm condition sets
the upper limit. Repeating with a 0.05 µm allowance leaves every individual
interval nonempty, yet no single payload satisfies them all: the largest
minimum is 1.074907 kg and the smallest maximum is 0.992114 kg.
Inspect `wall_endpoint_axial_payload_interval` on each candidate. This
interval covers static joint torque and two-tube axial and bending
displacement at the listed endpoint geometries. Other candidate checks still
qualify the specified target and reserve loads independently.

#### Selecting stock for variation around an operating payload

`--selection-objective max-symmetric-payload` selects the qualified stock
with the largest symmetric payload tolerance about `--target-kg`. Supply
`--beam-axial-limit-m`; the objective enables the endpoint interval calculation.
For a common interval [L, U] containing target T, the score is the smaller of
T − L and U − T. If U is unbounded the lower side still limits the score.
Equal scores favor lower nominal link mass, then smaller upper and forearm
wall gauges, in that order. Sampled stress, torque, reserve, mass budget and
other configured acceptance checks still gate selection at the specified
loads. The tolerance itself covers static output torque and axial-plus-bending
tool displacement at the modeled endpoints.

Repeat the preceding extended-pose example with `--upper-walls-m .003 .004
--forearm-walls-m .003 .004 --target-kg 1 --required-reserve-kg 0
--selection-objective max-symmetric-payload`, keeping the same payload center,
undersize and 1 µm ceiling. Minimum mass favors 3/3 mm with **±0.049615 kg**
of tolerance. Maximizing tolerance selects 4/4 mm with **±0.122148 kg**,
or 0.877852 to 1.122148 kg. The 3.6/4 mm manufacturing endpoint sets the
lower limit. A 1.9 kg nominal link-mass budget restores 3/3 mm as the best
eligible stock. The named-center comparison uses the smallest score across
the stated centers.

#### Extending payload tolerance to tube root normal stress

Add `--capacity-root-stress` to wall selection to apply the existing
`--stress-limit-pa` over the entire payload interval. Optional
`--root-tension-limit-pa` and `--root-compression-limit-pa` tighten their
respective sides. At each pose and actual wall geometry the solver intersects
the torque and axial-plus-bending displacement interval with the signed
axial-plus-bending stress bounds at each physical corner of both tube roots.
The standalone payload command accepts `--beam-axial-stress-limit-pa PA` for a
symmetric allowable. Both commands require a beam axial displacement tolerance.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .002 .004 --forearm-walls-m .002 .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 1000000 --root-compression-limit-pa 800000 \
  --tool-limit-m .001 --beam-axial-limit-m .001 --waypoints "$pose_file" --target-kg 1 \
  --wall-undersize-m .0001 .0001 --selection-objective max-symmetric-payload --capacity-root-stress
rm "$pose_file"
```

All four stock pairs pass the 1 kg target. With root stress checked only at
that load, minimum mass breaks the tolerance tie in favor of 2/2 mm. With
full-interval stress enabled, the 2/2 mm pair reaches its compressive limit
at **1.187870 kg**: the upper arm is 1.9 mm thick, its forearm is 2 mm, and
the extended upper-arm root corner (−y, −z) reaches **−0.800 MPa**. The
4/4 mm stock admits **0 to 2.535979 kg**, giving the full symmetric
**±1 kg** around the target. The selected tolerance now covers joint torque,
tube axial and bending displacement, and tube root normal stress. Other
configured gates, including buckling and torsional shear, apply to the
specified target and reserve cases.

#### Signed torsional wall shear over a payload interval

Use `--capacity-torsional-shear` with `--torsional-shear-limit-pa` to apply
the closed-tube shear limit throughout the torque and axial-plus-bending
displacement payload interval. Each pose and actual tube section supplies a
signed shear from link and fixed tool weights, plus a signed increment per
kilogram at the stated payload center. The resulting affine stress must
lie between the negative and positive allowable. This retains cancellation
when two gravity loads twist the tube in opposite directions. The standalone
payload command accepts `--beam-axial-shear-limit-pa` for the same check.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .004 --forearm-walls-m .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 100000000 --tool-limit-m .01 \
  --beam-axial-limit-m .01 --waypoints "$pose_file" --target-kg 1 --tool-mass-kg 1 \
  --tool-com-m 0 0 .1 --payload-com-m 0 0 -.1 --wall-undersize-m .0004 .0004 \
  --torsional-shear-limit-pa 5000 --capacity-torsional-shear
rm "$pose_file"
```

The 1 kg tool and 1 kg payload at opposing 100 mm offsets cancel their roll
moments. A deliberately tight 5 kPa shear budget admits **0.886899 to
1.113101 kg**. The 3.6 mm forearm governs: at the lower mass its wall
shear is +5 kPa, and at the upper mass it is −5 kPa. The report retains the
signed stress, its mass slope, the tube and the governing wall condition.
The calculation assumes uniform thin walls in a closed, single-cell section.
The shear check can be combined with full-interval root normal stress.
Von Mises stress, local buckling and the other point-load checks remain
evaluated at the specified target and reserve unless explicitly qualified.

#### Combined normal stress and torsional shear over a payload interval

Use `--capacity-von-mises` with `--von-mises-limit-pa` to qualify root
equivalent stress over the payload interval. For each tube, pose and actual
wall geometry, the normal stress σ at a specific root corner and the local
thin-wall torsional shear τ both vary linearly with payload mass. The solver
intersects the affine line (σ, √3 τ) with the disk of allowable von Mises
stress, then intersects the resulting intervals across all corners. This
combines stresses at the same location. A torque in one tube cannot contribute
to equivalent stress in another. The standalone payload command accepts
`--beam-axial-von-mises-limit-pa`.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .004 --forearm-walls-m .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 800000 --torsional-shear-limit-pa 400000 \
  --von-mises-limit-pa 800000 --tool-limit-m .001 --beam-axial-limit-m .001 --waypoints "$pose_file" \
  --target-kg 1 --payload-com-m 0 0 .4 --wall-undersize-m .0004 .0004 \
  --capacity-root-stress --capacity-torsional-shear --capacity-von-mises
rm "$pose_file"
```

With separate normal and torsional shear allowables the maximum mass is
**2.262028 kg**. The combined 0.8 MPa criterion reduces it to **1.846853 kg**.
At this mass the extended forearm with a 3.6 mm wall reaches −0.565711 MPa
normal stress and +0.326584 MPa shear at root corner (−y, −z). Their
equivalent stress is 0.800000 MPa. At 2 kg each separate allowable is met,
while the equivalent stress exceeds its limit. The interval applies to the
sampled poses and endpoint geometries under static gravity. It uses axial
and bending normal stress and single-cell torsional shear. Transverse shear
and local stress concentrations are outside this model.

#### Global column compression over the static payload interval

Use `--capacity-column` with the existing effective length factors, required
column load factor and column model. For each sampled pose, link and actual
wall geometry the solver uses the signed root compression from self-weight
and the fixed tool, plus the compression per kilogram of added payload.
Tension consumes no column capacity. Compression must stay below the modeled
critical force divided by the required load factor. With Euler-only screening,
a tube outside the elastic-column applicability range can qualify only in
noncompressive states. The Johnson–Euler option supplies a short-column
capacity using the specified compressive yield or the material yield proxy.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"up":[0,1.5707963267948966,0,0,0,0],"down":[0,-1.5707963267948966,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .004 --forearm-walls-m .004 \
  --limits-nm 100 100 100 100 100 100 --stress-limit-pa 100000000 --tool-limit-m .001 \
  --waypoints "$pose_file" --target-kg 3 --wall-undersize-m .0004 .0004 --beam-axial-limit-m .01 \
  --buckling-k-factors 2 2 --buckling-min-factor 3 --buckling-model johnson-euler --capacity-column
rm "$pose_file"
```

This axial-load benchmark deliberately uses vertical poses and a loose
displacement ceiling to isolate column behavior. The 3.6 mm forearm in the
upright pose governs. Its idealized Johnson capacity is **207.928 kN**,
giving **69.309 kN** allowable compression. The fixed compression is 7.667 N
and each added kilogram contributes 9.80665 N. The resulting mathematical
column boundary is **7066.802 kg**. At the 3 kg design target the same tube
carries only **37.087 N**. The large separation shows how little the column
criterion constrains this specific vertical load case. A robot payload rating
also requires evaluation of its working poses, joints, bearings, local
buckling, stresses and dynamic loads.

#### Local tube wall buckling throughout the payload interval

Add `--capacity-plate` to the wall selector to extend the existing root plate
screen over the static payload interval. For each pose and actual stock
geometry, both ends of each face's median line have signed axial-plus-bending
normal stresses that vary affinely with payload mass. Both must satisfy the
face compression ceiling. Using both fibers allows the controlling edge to
switch as the load changes. The plate model uses each face's median flat
width b, uniform thickness t, the supplied coefficient k and the elastic
critical stress `k π² E (t/b)² / [12 (1 − ν²)]`. If that stress exceeds the
specified proportional limit, the elastic model qualifies only noncompressive
loading on that face.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .001 --forearm-walls-m .001 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 100000000 --tool-limit-m .01 \
  --waypoints "$pose_file" --target-kg 3 --wall-undersize-m .0001 .0001 --beam-axial-limit-m .1 \
  --plate-buckling-k 4 --plate-proportional-limit-pa 180000000 --capacity-plate
rm "$pose_file"
```

For this idealized straight-arm case the common upper mass is **35.022279 kg**.
The governing upper-arm wall is 0.9 mm thick. At the compressed edge (−y,+z)
of its +z face, the 79.1 mm median width gives **34.252297 MPa** critical
stress. The equal-width opposite face ties under pure vertical bending.
This conservative root check assumes uniform compression at the worst edge
and the face restraint implied by k. It omits rounded corners, imperfections,
plate interaction, inelastic postbuckling and intermediate wall geometries.
The command reports a static model interval at the sampled poses.

#### Design factor for local plate buckling

`--plate-min-factor F` requires a critical-to-applied plate compression ratio
of at least F in the forward stock screen and in `--capacity-plate` payload
intervals. F defaults to 1 and must be finite and at least 1. The model first
checks the **unfactored** elastic critical stress against the compressive
proportional limit. For an applicable face, allowable compression equals
critical stress divided by F. A factor cannot extend the elastic model into
the inelastic range.

Repeat the preceding command with `--target-kg 20 --plate-min-factor 2`. In
the 0.9 mm upper-arm wall the applied compression is **19.727 MPa**. The
ideal critical stress is **34.252 MPa**, so factor 1 passes with an upper
mass of **35.0223 kg**. Factor 2 gives a **17.126 MPa** allowable and an
upper mass of **17.3102 kg**. The 20 kg target now fails at that manufacturing
endpoint. The interval calculation retains the existing compression from
self-weight when calculating the new mass limit.

#### Selecting tube stock for a 20 kg payload

The following sweep offers 1.0 and 1.2 mm nominal walls for both links. It
selects the lightest passing arm at each design factor. The extended pose,
payload, external tube dimensions and 0.1 mm wall undersize stay fixed.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
for factor in 1 2; do
  python -m projects.manipulator.wall_sizing \
    --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 \
    --waypoints "$pose_file" --target-kg 20 --wall-undersize-m .0001 .0001 \
    --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 100000000 \
    --tool-limit-m .01 --beam-axial-limit-m .1 --capacity-plate \
    --plate-buckling-k 4 --plate-proportional-limit-pa 180000000 --plate-min-factor "$factor" |
    python -c 'import json,sys; s=json.load(sys.stdin)["selected"]; print(s["upper_wall_m"], s["forearm_wall_m"], s["arm_link_mass_kg"], max(e["peak_tool_displacement_m"] for e in s["endpoints"].values()))'
done
rm "$pose_file"
```

| Plate factor | Nominal upper / forearm wall | Nominal arm link mass | Largest static tool deflection across wall endpoints |
| --- | --- | ---: | ---: |
| 1 | 1.0 / 1.0 mm | 1.350357 kg | 0.912592 mm |
| 2 | 1.2 / 1.0 mm | 1.378313 kg | 0.809813 mm |

At factor 2, keeping the 1.0 mm upper tube fails the upper-arm +z wall
compression check with either forearm gauge. The thicker upper tube adds
27.956 g. Both selected designs reach their largest tool deflection when both
walls take the full undersize.

#### Selecting stock against a tighter tool deflection limit

At a fixed plate design factor of 2, lowering the tool displacement ceiling
from 0.85 to 0.80 mm requires a thicker forearm for the same 20 kg payload.
The report's `selected_tool_displacement_headroom` records the limit minus the
largest modeled tool displacement across sampled poses, wall endpoints and
the target and optional reserve loads. All three lengths are in meters.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
for limit in .00085 .00080; do
  python -m projects.manipulator.wall_sizing \
    --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 \
    --waypoints "$pose_file" --target-kg 20 --wall-undersize-m .0001 .0001 \
    --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 100000000 \
    --plate-buckling-k 4 --plate-proportional-limit-pa 180000000 --plate-min-factor 2 \
    --tool-limit-m "$limit" |
    python -c 'import json,sys; r=json.load(sys.stdin); s=r["selected"]; print(s["upper_wall_m"], s["forearm_wall_m"], r["selected_tool_displacement_headroom"])'
done
rm "$pose_file"
```

| Tool displacement limit | Upper / forearm nominal wall | Worst displacement | Headroom |
| --- | --- | ---: | ---: |
| 0.85 mm | 1.2 / 1.0 mm | 0.809813 mm | 0.040187 mm |
| 0.80 mm | 1.2 / 1.2 mm | 0.753343 mm | 0.046657 mm |

Both maxima occur at the extended pose with both walls reduced by 0.1 mm.
At the tighter limit the original pair exceeds the allowance by 0.009813 mm.

#### Closest stock pair when tool displacement alone exceeds the limit

When the selector finds no qualifying stock, `closest_displacement_only_miss`
gives the smallest required reduction in worst-case tool displacement among
pairs that pass every other configured selection gate. A null value means
no pair qualifies for this diagnostic. Ties resolve by nominal link mass,
then upper and forearm gauge. The reported reduction measures the design
shortfall at the existing ceiling.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 \
  --waypoints "$pose_file" --target-kg 20 --wall-undersize-m .0001 .0001 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 100000000 \
  --plate-buckling-k 4 --plate-proportional-limit-pa 180000000 --plate-min-factor 2 \
  --tool-limit-m .00075 |
  python -c 'import json,sys; print(json.load(sys.stdin)["closest_displacement_only_miss"])'
rm "$pose_file"
```

At 20 kg, the 1.2 / 1.2 mm pair reaches **0.753343 mm** against a 0.750 mm
ceiling. It needs **3.343 µm** less tool displacement at the extended pose
with both walls reduced. Adding a 1.38 kg link mass budget excludes that pair.
The closest remaining pair, 1.2 / 1.0 mm, needs **59.813 µm** less displacement.

#### Minimum mass budget for 20 kg plus a 1 kg reserve

Screen the extended and upright poses at 20 and 21 kg. The 0.80 mm tool
displacement ceiling and plate factor of 2 leave one load-qualified stock
pair. The sweep below compares a 1.38 kg link budget with the exact nominal
mass of that pair.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"upright":[0,1.5707963267948966,0,0,0,0],"extended":[0,0,0,0,0,0]}' > "$pose_file"
for budget in 1.38 1.398740606030769; do
  python -m projects.manipulator.wall_sizing \
    --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 \
    --waypoints "$pose_file" --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
    --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 100000000 --tool-limit-m .0008 \
    --plate-buckling-k 4 --plate-proportional-limit-pa 180000000 --plate-min-factor 2 \
    --link-mass-budget-kg "$budget" |
    python -c 'import json,sys; r=json.load(sys.stdin); print(r["selected"] is not None, r["link_mass_budget"])'
done
rm "$pose_file"
```

The 1.2 / 1.2 mm pair needs **18.740606 g** of additional link mass budget.
At the exact threshold its mass budget spare is zero. In the rejected report,
`link_mass_budget.lightest_load_qualified_tool_headroom` identifies the
limiting tool displacement for this pair. At 21 kg in the extended pose
with both walls reduced, displacement is **0.790390 mm**, leaving
**9.610 µm** before the displacement ceiling. Link mass is evaluated at
nominal geometry and stays constant across poses and payloads.

#### Which joint runs closest to its static holding rating?

The scenario selector reports two joint names in the selected stock's
`holding_torque_envelope`. `highest_utilization_joint` maximizes the
dimensionless required-to-rated torque ratio. `least_spare_joint` minimizes
rated minus required torque in N·m. Each name indexes the existing `joints`
table and its governing pose, payload case and wall geometry. Required output
torque includes the static margin on the absolute gravity moment.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"upright":[0,1.5707963267948966,0,0,0,0],"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload_scenarios --scenario center 0 0 0 \
  --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 \
  --waypoints "$pose_file" --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 50 180 150 50 52 50 --stress-limit-pa 100000000 --tool-limit-m .0008 |
  python -c 'import json,sys; e=json.load(sys.stdin)["selected"]["holding_torque_envelope"]; print([(k, e[k], e["joints"][e[k]]["required_nm"], e["joints"][e[k]]["spare_nm"]) for k in ("highest_utilization_joint","least_spare_joint")])'
rm "$pose_file"
```

For the selected 1.2 / 1.2 mm pair the shoulder uses **91.02%** of its
180 N·m rating (163.830 N·m required, 16.170 N·m spare). Wrist pitch has
the smallest absolute headroom, **8.634 N·m**, on a 52 N·m rating (43.366 N·m
required, 83.40% utilized). Both peak with the 21 kg reserve at full extension
and nominal wall thickness. The static margin is 1.3.

#### Standstill rating that governs a gearbox option

For a chosen stock pair, `selected_stock.holding_rating_comparison` ranks
the modeled motor and gearbox holding constraints by required torque divided
by the rating on that shaft. The comparison includes supplied symmetric and
directional output ratings. A zero-rated, unloaded direction passes the
existing directional check and has an undefined utilization (`null`).
`governing_checks` retains all exact ties. Motor torque uses the specified
blocked torque transfer factor and the magnitude of the signed reduction.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.gearbox_catalog --scenario center 0 0 0 --joint j2_shoulder \
  --upper-walls-m .0012 --forearm-walls-m .0012 --waypoints "$pose_file" \
  --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 50 180 150 50 52 50 --stress-limit-pa 100000000 --tool-limit-m .0008 \
  --gearbox A -60 .8 --gearbox B 60 .8 --motor-rating-nm 4 \
  --joint-speed-rad-s 1 --motor-limit-rad-s 100 \
  --gearbox-output-rating-nm A 220 --gearbox-output-rating-nm B 180 \
  --gearbox-directional-rating-nm B 170 0 |
  python -c 'import json,sys; print([(o["name"], o["selected_stock"]["holding_rating_comparison"]["governing_checks"], o["selected_stock"]["holding_rating_comparison"]["peak_utilization"]) for o in json.load(sys.stdin)["options"]])'
rm "$pose_file"
```

At 21 kg the extended nominal arm requires **163.830 N·m** at the shoulder,
including the 1.3 static margin. Both options require **3.413 N·m** at the
motor. Option A's 4 N·m motor governs at **85.33%**. For option B the
positive gearbox rating of 170 N·m governs at **96.37%**, so increasing
only the motor rating would leave its governing utilization unchanged.

#### Reduction ratio tradeoff between static holding and speed

For each feasible gearbox, `selected_stock.independent_rating_checks`
compares peak standstill utilization with the speed utilization implied by
the required joint speed. Kinematic motor speed equals joint speed times
the absolute reduction. Equal utilizations retain both governing checks.
The two ratios correspond to independent operating conditions. Torque
availability during a loaded move requires a motor torque–speed curve,
a trajectory and the corresponding dynamic loads.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.gearbox_catalog --scenario center 0 0 0 --joint j2_shoulder \
  --upper-walls-m .0012 --forearm-walls-m .0012 --waypoints "$pose_file" \
  --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 50 180 150 50 52 50 --stress-limit-pa 100000000 --tool-limit-m .0008 \
  --gearbox A -60 .8 --gearbox B 80 .8 --motor-rating-nm 4 \
  --joint-speed-rad-s 1 --motor-limit-rad-s 90 |
  python -c 'import json,sys; print([(o["name"], o["selected_stock"]["independent_rating_checks"]) for o in json.load(sys.stdin)["options"]])'
rm "$pose_file"
```

| Reduction magnitude | Motor holding utilization at 21 kg | Motor speed utilization at 1 rad/s joint speed | Motor speed spare | Governing check |
| --- | ---: | ---: | ---: | --- |
| 60 | 85.33% | 66.67% | 30 rad/s | Standstill holding |
| 80 | 64.00% | 88.89% | 10 rad/s | Kinematic speed |

#### Motor torque and speed at the same motion sample

`motion_torque --motor-curve JOINT SIGNED_IDEAL_RATIO ZERO_SPEED_NM MAX_RAD_S AT_MAX_NM`
checks a user-supplied straight-line motor torque rating from standstill to
maximum speed. Repeat the flag for each modeled drive. At each sampled instant,
motor speed equals the signed reduction times joint velocity and motor torque
equals inverse-dynamics joint torque divided by that reduction. The torque
margin applies to the absolute motor demand. The report retains the smallest
torque headroom on each leg, or the highest out-of-range speed when the curve
does not cover the move. Witness times are measured from the start of each leg.

```sh
python -m projects.manipulator.motion_torque \
  --start-rad 0 0 0 0 0 0 --end-rad 0 .5 0 0 0 0 \
  --limits-nm 1000 1000 1000 1000 1000 1000 \
  --duration-s .8 --return-duration-s 1.6 --payload-kg 3 --samples 9 \
  --motor-curve j2_shoulder -50 1.5 80 .1 |
  python -c 'import json,sys; r=json.load(sys.stdin); print(r["joints"]["j2_shoulder"]["motor_curve"], r["cycle"]["passes"])'
```

With 3 kg at the tip, the outbound shoulder needs **0.5340 N·m** at
**−58.594 rad/s** at 0.4 s. The curve provides **0.4746 N·m**, a deficit of
**0.0594 N·m**. At the corresponding return pose, 0.8 s into the slower leg,
the motor turns at **+29.297 rad/s**. Demand is **0.5340 N·m** and available
torque is **0.9873 N·m**. The return passes and the cycle fails.

This sampled model assumes an ideal rigid transmission and symmetric motor
capacity in motoring and braking. The curve is illustrative. Drive current,
voltage, thermal transients, losses, rotor inertia and continuous-time maxima
require separate evaluation. The analytical duration interval covers the
joint torque limits and excludes the sampled motor curve.

#### Separate motor torque rating while braking

`--motor-braking-curve JOINT ZERO_SPEED_INTERCEPT_NM AT_MAX_NM` supplies a
second torque envelope for samples with negative motor shaft power. It shares
the primary curve's speed range and signed ideal reduction. At zero speed the
primary standstill rating applies, including endpoint holds. With the braking
option omitted, the primary curve applies in both power directions.

```sh
python -m projects.manipulator.motion_torque \
  --start-rad 0 0 0 0 0 0 --end-rad 0 .5 0 0 0 0 \
  --limits-nm 1000 1000 1000 1000 1000 1000 \
  --duration-s .8 --return-duration-s 1.6 --payload-kg 3 --samples 9 \
  --motor-curve j2_shoulder -50 1.5 80 1 --motor-braking-curve j2_shoulder .6 .1 |
  python -c 'import json,sys; r=json.load(sys.stdin); print(r["joints"]["j2_shoulder"]["motor_curve"], r["cycle"]["passes"])'
```

The symmetric primary rating passes both legs. With the separate braking
rating, the outbound move retains **0.5454 N·m** of headroom. At **1.0 s**
into the return, shaft speed is **+25.749 rad/s** and physical torque is
**−0.43665 N·m**. Including the 1.3 margin requires **0.56765 N·m**;
the braking curve permits **0.43907 N·m**. The deficit is **0.12858 N·m**.
The sign of shaft power identifies mechanical energy absorption. Electrical
recovery depends on the drive, bus and energy storage architecture.

#### Mechanical transmission losses in the motor curve screen

`--transmission-efficiency JOINT MOTOR_TO_OUTPUT OUTPUT_TO_MOTOR` assigns
separate moving efficiencies in (0, 1] to a joint with a motor curve.
For signed reduction r, motor speed is r times joint speed. Under positive
joint shaft power, motor torque equals joint torque divided by r and by the
motor-to-output efficiency. Under negative power it equals joint torque
times the output-to-motor efficiency divided by r. Consequently the input
shaft supplies more power than the output delivers in either direction.
The two efficiencies default to one. At zero speed this model explicitly
assumes ideal holding torque transfer; a moving efficiency gives no
standstill loss measurement.

```sh
python -m projects.manipulator.motion_torque \
  --start-rad 0 0 0 0 0 0 --end-rad 0 .5 0 0 0 0 \
  --limits-nm 1000 1000 1000 1000 1000 1000 \
  --duration-s .8 --return-duration-s 1.6 --payload-kg 3 --samples 9 \
  --motor-curve j2_shoulder -50 1.5 80 1 --motor-braking-curve j2_shoulder .6 .1 \
  --transmission-efficiency j2_shoulder .8 .7 |
  python -c 'import json,sys; r=json.load(sys.stdin); print(r["joints"]["j2_shoulder"]["motor_curve"], r["cycle"]["passes"])'
```

At the outbound governing sample, a driving efficiency of 0.8 raises
the required motor torque from 0.63273 to **0.79091 N·m**. On return,
a backdriving efficiency of 0.7 reduces required motor braking torque from
0.56765 to **0.39735 N·m**, leaving **0.04172 N·m** of headroom. Both sampled
legs now pass the supplied curves. The reduction in absorbed motor power
represents mechanical transmission loss. Gearbox thermal capacity and
electrical recovery would require additional models.

#### Transmission energy loss over a repeated cycle

Each modeled motor curve includes `mechanical_work` at the motor and joint
shafts for both legs. Work is integrated on the base power grid, splitting
each linear segment at a power sign change. The driving and braking work are
then scaled by their respective transmission efficiencies. Their difference
between the motor and joint shafts gives the mechanical energy dissipated.
The torque design margin affects rating checks only. Stationary dwells add
time to the period and zero mechanical work under the assumed holding model.

```sh
python -m projects.manipulator.motion_torque \
  --start-rad 0 0 0 0 0 0 --end-rad 0 .5 0 0 0 0 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --payload-kg 3 --samples 9 \
  --duration-s .8 --return-duration-s 1.6 --endpoint-dwells-s .4 .6 \
  --motor-curve j2_shoulder -50 1.5 80 1 --transmission-efficiency j2_shoulder .8 .7 |
  python -c 'import json,sys; r=json.load(sys.stdin); print(r["joints"]["j2_shoulder"]["motor_curve"]["mechanical_work"], r["cycle"]["modeled_transmission_loss"])'
```

On the outbound leg, 12.7008 J at the motor delivers 10.1607 J at the joint,
dissipating **2.5402 J**. On return, the joint supplies 10.1607 J and the motor
shaft absorbs 7.1125 J, dissipating **3.0482 J**. The modeled shoulder therefore
dissipates **5.5884 J per cycle**, averaging **1.6436 W** over 3.4 s including
1.0 s of dwell. The cycle total covers only the joints listed in
`modeled_transmission_loss.joints`. A thermal prediction also requires
heat-transfer data and other loss sources such as motor winding resistance.

#### Minimum extra dwell for a transmission loss budget

`--mean-transmission-loss-limit-w JOINT WATTS` sets a positive cycle-average
mechanical loss budget for a modeled transmission. Repeat it for each rated
joint. With fixed travel times and payloads, a drive dissipating E joules
per cycle needs a period of at least E divided by its watt budget. The
longest required period governs. The report subtracts the existing cycle
period, including its current dwells, to obtain the minimum extra stationary
time. Additional dwell changes the modeled gearbox average. Motor holding
current and other thermal loads require their own checks.

```sh
python -m projects.manipulator.motion_torque \
  --start-rad 0 0 0 0 0 0 --end-rad 0 .5 0 0 0 0 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --payload-kg 3 --samples 9 \
  --duration-s .8 --return-duration-s 1.6 --endpoint-dwells-s .4 .6 \
  --motor-curve j2_shoulder -50 1.5 80 1 --transmission-efficiency j2_shoulder .8 .7 \
  --mean-transmission-loss-limit-w j2_shoulder 1.2 |
  python -c 'import json,sys; r=json.load(sys.stdin); print(r["cycle"]["transmission_loss_limits"])'
```

With 5.588359 J dissipated over 3.4 s, the shoulder averages **1.643635 W**.
A **1.2 W** budget needs a **4.656966 s** period, or **1.256966 s** of extra
dwell. The reported cycle verdict retains all configured motion checks.

#### Can the loss-budget dwell fit the production cycle?

`--max-cycle-time-s` includes outbound travel, return travel and both
existing dwells. The current cycle must meet this deadline and every configured
operating limit to pass. The separate `time_budget.loss_schedule_feasible`
field answers a narrower scheduling question: whether the existing period
plus the dwell needed by the most restrictive transmission loss budget fits
the deadline. Other checks, including dwell-dependent motor RMS torque,
must be evaluated on the actual schedule.

```sh
for deadline in 4.5 4.7; do
  python -m projects.manipulator.motion_torque \
    --start-rad 0 0 0 0 0 0 --end-rad 0 .5 0 0 0 0 \
    --limits-nm 1000 1000 1000 1000 1000 1000 --payload-kg 3 --samples 9 \
    --duration-s .8 --return-duration-s 1.6 --endpoint-dwells-s .4 .6 \
    --motor-curve j2_shoulder -50 1.5 80 1 --transmission-efficiency j2_shoulder .8 .7 \
    --mean-transmission-loss-limit-w j2_shoulder 1.2 --max-cycle-time-s "$deadline" |
    python -c 'import json,sys; c=json.load(sys.stdin)["cycle"]; print(c["passes"], c["time_budget"])'
done
```

The current 3.4 s cycle meets either deadline but exceeds the 1.2 W loss
budget. Holding the travel times fixed requires a period of **4.656966 s**.
A **4.5 s** deadline misses that period by **0.156966 s**. A **4.7 s**
deadline can accommodate the extra dwell with **0.043034 s** to spare.

With both deadline and mean-loss limits supplied, the same command returns
`time_budget.transmission_energy_at_deadline` for each rated drive. Its
allowable energy is the watt budget multiplied by the full deadline.
The modeled cycle loss stays fixed when only the stationary dwell changes.

| Deadline | Shoulder allowable loss | Modeled loss | Required reduction in loss per cycle |
| ---: | ---: | ---: | ---: |
| 4.5 s | 5.4000 J | 5.5884 J | 0.1884 J |
| 4.7 s | 5.6400 J | 5.5884 J | 0 J |

A positive shortfall quantifies the mechanical loss reduction required to
keep the stated deadline and watt budget. A zero shortfall says only that
the energy fits. The fixed travel and existing dwells must also fit the
deadline, as recorded by `current_meets_deadline`.

#### Which tube wall tolerance contributes more to tool deflection?

For the selected stock, `selected_tool_displacement_with_one_wall_nominal`
reports the change in worst static tool displacement if one link is supplied
at its nominal wall thickness. The other link retains its specified undersize.
Each comparison searches the remaining manufacturing endpoints, sampled poses
and target and reserve loads independently. The nominal stock pair stays fixed.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0],"upright":[0,1.5707963267948966,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 \
  --waypoints "$pose_file" --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 100000000 --tool-limit-m .0008 \
  --plate-buckling-k 4 --plate-proportional-limit-pa 180000000 --plate-min-factor 2 |
  python -c 'import json,sys; r=json.load(sys.stdin); print(r["selected_tool_displacement_headroom"], r["selected_tool_displacement_with_one_wall_nominal"], r["selected_root_normal_stress_headroom"], r["selected_root_normal_stress_with_one_wall_nominal"])'
rm "$pose_file"
```

| Thickness condition, nominal stock 1.2 / 1.2 mm | Worst displacement | Reduction from original allowances |
| --- | ---: | ---: |
| Both walls may be 0.1 mm undersize | 0.790390 mm | — |
| Upper arm held at nominal | 0.749953 mm | 40.437 µm |
| Forearm held at nominal | 0.768197 mm | 22.193 µm |

For this arm the upper tube offers the larger displacement reduction.
The governing case remains the extended pose with 21 kg in all three runs.
These differences describe the specified discrete thickness endpoints;
intermediate gauges and statistical manufacturing variation require additional
measurements or calculations.


The same command reports peak absolute longitudinal normal stress at the
upper-arm or forearm tube root. The beam model combines axial loading and
bending about both section axes at the extreme fiber. The reported headroom
is the specified root normal stress limit minus this peak. Torsional shear,
local buckling and stress concentrations require separate checks.

| Thickness condition | Peak root normal stress | Headroom to 100 MPa | Governing geometry |
| --- | ---: | ---: | --- |
| Both walls may be 0.1 mm undersize | 17.274687 MPa | 82.725313 MPa | Upper wall reduced, forearm nominal |
| Upper arm held at nominal | 15.901205 MPa | 84.098795 MPa | Both nominal |
| Forearm held at nominal | 17.274687 MPa | 82.725313 MPa | Upper wall reduced, forearm nominal |

The upper-arm root governs at full extension with the 21 kg reserve load.
Holding the upper arm at nominal reduces this peak by **1.373482 MPa**.
Holding the forearm at nominal leaves peak stress unchanged even though it
reduces the worst tool displacement by 22.193 µm.

#### Which limit governs the selected stock: root stress or tool displacement?

`selected_stress_displacement_comparison` divides the worst absolute root
normal stress by its stress limit and the worst tool displacement by its
displacement limit. The larger dimensionless fraction identifies the tighter
of these two design checks. Exact ties retain both names. Each fraction has
its own witness because the worst manufacturing endpoint or pose can differ.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0],"upright":[0,1.5707963267948966,0,0,0,0]}' > "$pose_file"
for stress_limit in 100000000 17400000; do
  python -m projects.manipulator.wall_sizing \
    --upper-walls-m .0012 --forearm-walls-m .0012 --waypoints "$pose_file" \
    --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
    --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa "$stress_limit" --tool-limit-m .0008 |
    python -c 'import json,sys; print(json.load(sys.stdin)["selected_stress_displacement_comparison"])'
done
rm "$pose_file"
```

The 21 kg extended pose produces **17.274687 MPa** with the upper tube alone
undersize and **0.790390 mm** with both tubes undersize. At a 100 MPa allowable,
stress uses **17.27%** and displacement uses **98.80%** of the 0.80 mm ceiling.
Reducing the stress allowable to 17.4 MPa raises stress utilization to
**99.28%** and makes stress the tighter check for the same stock.

#### Catalog stock with the largest stress and deflection margin

`qualified_by_stress_displacement_margin` ranks every eligible stock pair.
The first entry maximizes the smaller of the fractional stress and deflection
headrooms. Exact ties prefer lower nominal link mass, then smaller upper and
forearm wall gauges in that order. Every configured qualification and budget
gate still applies. The list is empty if no stock is eligible. The normal
`selected` result continues to follow the configured selection objective.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 --waypoints "$pose_file" \
  --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 21000000 --tool-limit-m .001 |
  python -c 'import json,sys; r=json.load(sys.stdin); print([(s["upper_wall_m"], s["forearm_wall_m"], s["minimum_fractional_headroom"]) for s in r["qualified_by_stress_displacement_margin"]])'
rm "$pose_file"
```

At the 21 kg reserve load, the default minimum-mass choice is the 1.0 / 1.0 mm
pair (1.350357 kg). Its smaller headroom is **0.34%**. The 1.2 / 1.2 mm pair
(1.398741 kg) raises that headroom to **17.74%**: root stress uses 82.26%
of its 21 MPa limit and tool displacement uses 79.04% of its 1 mm limit.
Adding `--link-mass-budget-kg 1.38` removes the heavier pair. The largest
remaining margin is **8.57%**, for 1.2 / 1.0 mm stock.

#### Minimum mass with a required common stress and displacement headroom

Set `--min-stress-displacement-headroom` to a fraction between 0 and 1.
At each sampled pose, target or reserve load, and discrete manufacturing
endpoint, both remaining fractions must meet that value. Equality qualifies.
The default value is zero. A value of one allows zero demand only. With the
default minimum-mass objective the lightest qualifying pair is selected.
This extra requirement applies to the configured point loads; the separately
reported inverse payload intervals retain their stated physical limits.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
for margin in 0 .08 .10 .18; do
  python -m projects.manipulator.wall_sizing \
    --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 --waypoints "$pose_file" \
    --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
    --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 21000000 --tool-limit-m .001 \
    --min-stress-displacement-headroom "$margin" |
    python -c 'import json,sys; s=json.load(sys.stdin)["selected"]; print((s["upper_wall_m"], s["forearm_wall_m"], s["arm_link_mass_kg"]) if s else None)'
done
rm "$pose_file"
```

For this catalog the 0% request selects 1.0 / 1.0 mm (1.350357 kg), 8%
selects 1.2 / 1.0 mm (1.378313 kg), and 10% selects 1.2 / 1.2 mm
(1.398741 kg). No pair can supply 18% common headroom at the operating loads.

#### Shortfall when no stock meets the common headroom

If a positive common headroom request leaves no selected pair,
`closest_common_headroom_only_miss` reports the otherwise eligible stock
with the smallest shortfall. The record includes the requested and achievable
fractions, per-check utilization and governing evidence. A null result means
all stock failed at least one additional constraint. The diagnostic does
not qualify a design at the requested headroom.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
for budget in 1.4 1.38; do
  python -m projects.manipulator.wall_sizing \
    --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 --waypoints "$pose_file" \
    --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
    --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 21000000 --tool-limit-m .001 \
    --min-stress-displacement-headroom .18 --link-mass-budget-kg "$budget" |
    python -c 'import json,sys; p=json.load(sys.stdin)["closest_common_headroom_only_miss"]; print(p["upper_wall_m"],p["forearm_wall_m"],p["minimum_fractional_headroom"],p["shortfall_fraction"])'
done
rm "$pose_file"
```

With a 1.40 kg mass budget, 1.2 / 1.2 mm stock achieves **17.7396%**,
missing 18% by **0.2604 percentage points**. With a 1.38 kg budget the
closest pair becomes 1.2 / 1.0 mm, achieving **8.5655%** and missing by
**9.4345 percentage points**. Replaying each attainable fraction admits
its corresponding stock while retaining the other constraints.

#### Keep the headroom or keep the mass budget

The mass and headroom diagnostics answer complementary design questions
when neither constraint can be relaxed implicitly. Use the two fields
together to quantify the least change to each constraint while preserving
the other one.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 --waypoints "$pose_file" \
  --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 21000000 --tool-limit-m .001 \
  --min-stress-displacement-headroom .10 --link-mass-budget-kg 1.38 |
  python -c 'import json,sys; r=json.load(sys.stdin); b=r["link_mass_budget"]; h=r["closest_common_headroom_only_miss"]; print("Hold headroom:", b["lightest_load_qualified"], "extra kg:", b["minimum_shortfall_kg"]); print("Hold mass:", h["upper_wall_m"], h["forearm_wall_m"], "achievable fraction:", h["minimum_fractional_headroom"])'
rm "$pose_file"
```

| Constraint retained | Smallest change to the other constraint | Qualifying upper / forearm gauge |
| --- | --- | --- |
| 10% headroom | Raise the mass budget by 18.740606 g to 1.398740606030769 kg | 1.2 / 1.2 mm |
| 1.38 kg mass budget | Reduce required headroom by 1.434499 percentage points to 8.565501301998912% | 1.2 / 1.0 mm |

For an exact boundary replay, pass the full JSON mass or fractional headroom
value to the corresponding option. If a catalog contains no pair meeting
the requested headroom even without a mass cap, `minimum_shortfall_kg` is
null. Raising the budget alone cannot make that catalog feasible.

#### Intermediate stock options on the mass–headroom frontier

`mass_common_headroom_frontier` lists stock in ascending nominal mass.
A heavier pair appears only if it improves the smaller of the stress and
tool-displacement headrooms. Distinct gauges with identical mass and
headroom are retained. The mass budget and requested common headroom
classify each entry, so alternatives remain visible when no pair meets both.
All other checks, including the physical stress and displacement ceilings,
must pass.

Run the preceding 1.38 kg / 10% example and print
`r["mass_common_headroom_frontier"]`. The 21 kg case yields three alternatives.

| Upper / forearm wall | Nominal link mass | Common headroom | Meets mass budget | Meets headroom request |
| --- | ---: | ---: | --- | --- |
| 1.0 / 1.0 mm | 1.350357 kg | 0.34% | Yes | No |
| 1.2 / 1.0 mm | 1.378313 kg | 8.57% | Yes | No |
| 1.2 / 1.2 mm | 1.398741 kg | 17.74% | No | Yes |

The 1.0 / 1.2 mm pair weighs 1.370785 kg and achieves 0.29% common headroom.
The lighter 1.0 / 1.0 mm pair has more headroom, so the former is dominated.

#### Incremental mass cost of the next distinct headroom improvement

The same report's `mass_common_headroom_upgrades` compares adjacent frontier
levels. Each entry includes the current and following stock gauges, additional
link mass in kg and gain in percentage points. Distinct gauges with exactly
equal mass and headroom share a level. At equal mass a lower-headroom option
is dominated. A catalog with fewer than two distinct levels has no upgrades.

| Upgrade in the 21 kg example | Extra link mass | Common headroom gain |
| --- | ---: | ---: |
| 1.0 / 1.0 → 1.2 / 1.0 mm | 27.956 g | 8.229 percentage points |
| 1.2 / 1.0 → 1.2 / 1.2 mm | 20.428 g | 9.174 percentage points |

These increments are measured from the preceding stock pair. For example,
the final step adds 20.428 g to the intermediate arm, while the resulting
arm exceeds the 1.38 kg budget by 18.741 g.

#### Actuator holding demand for the stock alternatives

With `--compare-frontier-torques`, each mass/headroom frontier entry includes
the six joint output holding requirements and their changes from the first
(lightest) frontier pair. Each peak includes the configured static torque
margin (1.3 in this example) and is taken across the same poses, target and
reserve loads, and discrete wall endpoints. Each joint retains its own
governing witness. The delta compares peak magnitudes; different stock
can reach those peaks under different conditions.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0],"upright":[0,1.5707963267948966,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 --waypoints "$pose_file" \
  --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 1000 1000 1000 1000 1000 1000 --stress-limit-pa 21000000 --tool-limit-m .001 \
  --compare-frontier-torques |
  python -c 'import json,sys; print([(p["upper_wall_m"],p["forearm_wall_m"],p["holding_torques_by_joint"]["j2_shoulder"],p["holding_torques_by_joint"]["j3_elbow"]) for p in json.load(sys.stdin)["mass_common_headroom_frontier"]])'
rm "$pose_file"
```

| Upper / forearm gauge | Shoulder requirement | Elbow requirement | Change from lightest, shoulder / elbow |
| --- | ---: | ---: | ---: |
| 1.0 / 1.0 mm | 163.72362 N·m | 110.57046 N·m | 0 / 0 N·m |
| 1.2 / 1.0 mm | 163.75801 N·m | 110.57046 N·m | +0.03440 / 0 N·m |
| 1.2 / 1.2 mm | 163.82983 N·m | 110.59201 N·m | +0.10622 / +0.02155 N·m |

The nominal walls govern these holding loads with 21 kg at full extension.
Extra upper-arm mass increases shoulder demand and leaves the downstream
elbow demand unchanged. These figures concern static gravity loading.

#### Which joint uses the greatest share of its holding rating?

The frontier torque comparison reports each joint's `rating_nm` and
`utilization` (factored holding demand divided by that joint's rating).
Each stock pair's `governing_holding_joints` lists all joints sharing the
exact maximum. Look up those names in `holding_torques_by_joint` for their
individual load, wall endpoint and pose witnesses.

In the preceding two-pose command, set `--limits-nm 50 180 121.55 50 60 50`.
These illustrative ratings isolate a crossover between shoulder and elbow.
On 1.0 / 1.0 mm stock the elbow governs at **90.9671%** (110.57046 / 121.55
N·m), just above the shoulder's **90.9576%**. Thickening only the upper
arm makes the shoulder govern at **90.9767%**. With both walls at 1.2 mm,
the shoulder reaches **91.0166%**. The three maxima occur at the extended
nominal geometry with the 21 kg reserve load.

#### Joint output rating needed for a specified unused fraction

Add `--holding-rating-reserve .20` to the preceding shoulder/elbow example
to size each joint output rating for 20% unused capacity at peak static load.
This option enables the frontier torque comparison. For factored peak demand
D and requested fraction r, the minimum rating is D/(1−r). The report gives
this value and the additional capacity above the configured joint rating.
The existing 1.3 static margin has already been applied to D. This sizing
diagnostic applies to the stock on the reported frontier and leaves the
configured ratings in force for stock qualification.

At 21 kg with 1.2 / 1.2 mm stock the shoulder requires 163.82983 N·m.
Leaving 20% of the output rating unused requires **204.78729 N·m**,
or **24.78729 N·m** above the configured 180 N·m. The elbow requires
**138.24001 N·m**, or **16.69001 N·m** above 121.55 N·m. A modeled
zero-demand axis needs no additional capacity for this static load case.

#### One set of joint ratings for all eligible stock

`--holding-rating-reserve` also emits `common_holding_ratings_all_eligible`.
For each joint it gives the largest required rating across every stock pair
passing the active selection gates, including the mass budget and requested
structural headroom. Each joint records one governing nominal stock pair
and its own load, pose and wall-endpoint witness. Exact stock ties use the
first pair in ascending upper and forearm gauge order. An empty eligible set
has a stock count of zero and no joint ratings.

Add `--link-mass-budget-kg 1.38` to the preceding 20% joint reserve example.
Three of the four stock pairs qualify. The 1.0 / 1.2 mm pair, dominated on
the mass–structural-headroom frontier, governs the common shoulder and elbow
ratings. At the 21 kg extended pose with nominal walls, it needs **204.74429
N·m** shoulder and **138.24001 N·m** elbow rating. The heavier 1.2 / 1.2 mm
pair appears as an over-budget frontier alternative and is excluded from
these common ratings. Frontier-only peak comparisons would therefore use
a different set of geometries.

#### Select discrete joint output ratings

Supply `--holding-rating-candidate JOINT OUTPUT_NM` for each candidate.
The selector chooses the smallest listed static output rating meeting the
common requirement for every eligible stock pair. Exact equality passes.
If all candidates fall short, `shortfall_nm` gives the additional rating
above the strongest listed option. With no eligible stock the requirement
and shortfall are both null. Omitting the reserve uses zero additional
rating reserve. These options compare rating magnitudes only; the stock
qualification still uses the supplied joint limits.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing \
  --upper-walls-m .001 .0012 --forearm-walls-m .001 .0012 --waypoints "$pose_file" \
  --target-kg 20 --required-reserve-kg 1 --wall-undersize-m .0001 .0001 \
  --limits-nm 50 180 121.55 50 60 50 --stress-limit-pa 21000000 --tool-limit-m .001 \
  --link-mass-budget-kg 1.38 --holding-rating-reserve .20 \
  --holding-rating-candidate j2_shoulder 200 --holding-rating-candidate j2_shoulder 210 \
  --holding-rating-candidate j3_elbow 130 --holding-rating-candidate j3_elbow 135 |
  python -c 'import json,sys; print(json.load(sys.stdin)["holding_rating_catalog"])'
rm "$pose_file"
```

The shoulder requires 204.74429 N·m, so the catalog selects **210 N·m**.
The elbow requires 138.24001 N·m; its strongest option, 135 N·m, falls
short by **3.24001 N·m**.

#### Common catalog output rating for several axes

`--shared-rating-joints JOINT JOINT ...` selects the smallest rating listed
for every named axis that covers the largest of their common-stock torque
requirements. The report compares that value with each axis's independently
selected catalog rating. A disjoint set of catalogs has no common candidate;
a shared candidate below the requirement has a numerical shortfall. Matching
static output ratings alone establishes neither mounting compatibility nor
dynamic performance.

In the preceding three-stock example, supply the following candidates and
print `shared_holding_rating` from the JSON report.

```sh
--holding-rating-candidate j2_shoulder 210 --holding-rating-candidate j2_shoulder 220 \
--holding-rating-candidate j3_elbow 140 --holding-rating-candidate j3_elbow 220 \
--shared-rating-joints j2_shoulder j3_elbow
```

The individually selected ratings are 210 N·m for the shoulder and 140 N·m
for the elbow. **220 N·m** is the smallest common catalog choice for the
204.74429 N·m governing requirement. Standardizing on it adds **10 N·m** of
installed shoulder rating and **80 N·m** of installed elbow rating.

#### One reduction magnitude across multiple axes

`payload_scenarios --shared-reduction-joints` intersects the selected axes'
per-stock reduction intervals. Each named axis needs a standstill motor
rating, static torque transfer factor, required joint speed and motor
speed limit. The largest torque-derived lower bound and smallest speed-derived
upper bound determine the common interval. The original configured drives
still determine stock qualification. The interval is a sizing diagnostic
for each candidate, including a candidate rejected by a configured drive.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload_scenarios --scenario center 0 0 0 \
  --upper-walls-m .0012 --forearm-walls-m .0012 --waypoints "$pose_file" \
  --target-kg 21 --limits-nm 50 180 121.55 50 60 50 --stress-limit-pa 21000000 --tool-limit-m .001 \
  --static-drive j2_shoulder -52 .8 --motor-standstill-rating-nm j2_shoulder 4 --drive-speed-rad-s j2_shoulder 1 70 \
  --static-drive j3_elbow 52 .8 --motor-standstill-rating-nm j3_elbow 3 --drive-speed-rad-s j3_elbow 2 110 \
  --shared-reduction-joints j2_shoulder j3_elbow |
  python -c 'import json,sys; print(json.load(sys.stdin)["candidates"][0]["shared_reduction_interval"])'
rm "$pose_file"
```

The shoulder sets the lower bound at **51.196823** (163.82983 N·m divided by
4 N·m and 0.8); the elbow sets the upper bound at **55** (110 / 2 rad/s).
A shared magnitude of **52** satisfies both independent checks.
Reducing the elbow motor speed ceiling to 100 rad/s lowers the upper bound
to 50 and empties the intersection. The sign of the installed transmission
can differ by axis. Loaded torque at speed requires a separate motion screen.

#### Discrete common reduction magnitudes

Add `--shared-reduction-candidates 56 55 52 51 52` to the preceding command
before the pipe. For each wall pair, `shared_reduction_interval.viable_abs_ratios`
lists every supplied magnitude that meets the torque and speed bounds on the
named axes. Both bounds are inclusive; the output is sorted and
deduplicated. The 21 kg example returns **[52, 55]**. A ratio of 51 falls
below the shoulder holding requirement, and 56 exceeds the elbow speed limit.
A viable interval may contain no listed candidate, in which case the list
is empty. The candidate list is diagnostic and does not replace the configured
ratios or select a preferred catalog item.

#### Motor demand at each common catalog ratio

The same catalog run also returns `shared_reduction_interval.candidate_drive_demands`
for every offered ratio and named axis, including failed options. Motor holding
demand uses factored peak joint torque divided by the candidate reduction
magnitude and that drive's blocked torque transfer factor. Motor speed uses
the candidate magnitude times the requested joint speed. Both are divided
by their corresponding motor ratings to obtain separate utilizations.
Pass flags use the conservative ratio bounds. A value outside finite
floating-point range is reported as null.

For the preceding 21 kg example the two viable ratios trade lower motor
holding torque against higher speed.

| Ratio | Shoulder holding demand / rating | Shoulder speed / limit | Elbow holding demand / rating | Elbow speed / limit |
| ---: | --- | --- | --- | --- |
| 52 | 3.9382 / 4 N·m (98.46%) | 52 / 70 rad/s (74.29%) | 2.6585 / 3 N·m (88.62%) | 104 / 110 rad/s (94.55%) |
| 55 | 3.7234 / 4 N·m (93.09%) | 55 / 70 rad/s (78.57%) | 2.5135 / 3 N·m (83.78%) | 110 / 110 rad/s (100%) |

The elbow has zero speed headroom at 55. The catalog compares static
holding and kinematic speed independently; it does not predict moving
torque at the stated speed.

#### Independent motor headrooms on discrete common reductions

Add `--catalog-holding-headroom .02 --catalog-speed-headroom .02` and
`--shared-reduction-candidates 52 53 54 55` to the 21 kg example.
Each axis must leave at least 2% of its standstill motor rating and 2%
of its speed ceiling unused. At 52 the shoulder uses 98.46% of its holding
rating. At 54 and 55 the elbow uses 98.18% and 100% of its speed rating.
Only **53** satisfies both headrooms on both axes.

These fractions are independent and default to zero. Equality qualifies;
one requires zero demand in the corresponding check. The per-candidate
pass flags use the exact products of the supplied numeric values. The
continuous ratio interval describes the original motor limits, and
`viable_abs_ratios` applies the additional catalog headrooms.

#### Shared reductions with measured output backlash

In the 21 kg extended-arm command above, add the following arguments before
the pipe. Each span is the total flank-to-flank angular play at the joint
output, measured in radians. The assumed centered nominal pose leaves half
the span available in either direction.

```sh
--shared-reduction-candidates 52 55 \
--catalog-backlash 52 j2_shoulder .001 --catalog-backlash 52 j3_elbow .001 \
--catalog-backlash 55 j2_shoulder .004 --catalog-backlash 55 j3_elbow .004 \
--catalog-backlash-limit-m .0008
```

Both ratios meet the motor holding and speed limits. For 52, the conservative
bound on tool-origin displacement is **0.503481 mm** at the extended pose.
For 55, a simultaneous shoulder and elbow flank configuration displaces
the tool origin **2.013922 mm**, exceeding the 0.8 mm allowance.
The catalog therefore returns `viable_abs_ratios = [52]`.

Supply measured or specified play for each candidate and every shared axis
(up to three). The check uses the existing rigid-arm forward kinematics at
each sampled pose, independently of the payload and wall gauge. Each
candidate's `tool_origin_backlash` record identifies the worst observed corner
and the conservative upper bound over the full play ranges. If these fall
on opposite sides of the allowance, the result is `inconclusive` and the
ratio is omitted from the viable list. The allowance covers gearbox play
alone. Elastic deflection has a separate limit.

To measure the play at a probe tip, add `--catalog-backlash-tcp-m .35 0 0`
to the same command. This places the measurement point 350 mm along the
local tool X axis. At the extended pose the observed tip excursions are
**0.853481 mm** for ratio 52 and **3.413921 mm** for ratio 55. Both exceed
the 0.8 mm allowance, so the viable list is empty. The nonzero offset
uses the `tcp_backlash` output field, including the nominal and displaced
world coordinates at the witness. Omission or an explicit zero offset
preserves the `tool_origin_backlash` record. The TCP specifies the
measurement location; payload mass and center of mass remain separate inputs.

A camera or gripper can also have a tolerance on the orientation of its
full tool frame. Add `--catalog-backlash-orientation-limit-rad .00075`
to the 21 kg tool-origin example. At ratio 52 the TCP position remains
within 0.8 mm, but aligned shoulder and elbow flank offsets of 0.0005 rad
each produce **0.001 rad** of rotation. Neither catalog candidate meets
both limits. Increasing the angular limit to **0.001 rad** admits 52.

The optional `frame_orientation` record reports the principal rotation
angle between nominal and perturbed tool frames, including roll. Its corner
witness comes from forward kinematics. The rotation-distance triangle
inequality bounds every intermediate combination by the sum of the joint
half-spans, capped at π radians. A corner above the limit demonstrates a
failure. A bound at or below the limit qualifies the candidate. All other
cases remain inconclusive and drop out of the viable list. A fixed offset
of the measurement point changes position error only.

For a probe whose reading is insensitive to roll, specify its tool-local
measurement direction with `--catalog-backlash-pointing X Y Z LIMIT_RAD`.
In the same extended-arm catalog run, replace the full-frame allowance
with `--catalog-backlash-pointing 0 0 1 0`. The two joints rotate about
the tool Z direction in this pose, so the upper bound on Z-axis pointing
error is zero and ratio 52 passes. With `--catalog-backlash-pointing 1 0 0 .00075`,
the tool X direction turns by **0.001 rad** at a ratio-52 flank and the
viable list is empty. Position, full-frame rotation and pointing each
apply when their respective checks are specified.

The `axis_pointing` record gives the nominal and perturbed world directions
at the worst observed corner. Its continuous bound sums single-axis angular
excursions at each sampled pose, capped at π. In a base-to-tip sequence
of joint perturbations, all downstream angles are still nominal at each
step, and upstream motion preserves the angle between the joint and tool
axes. The spherical triangle inequality therefore covers simultaneous
intermediate offsets as well as the sampled corners.

#### Size joint play for a pointing tolerance

Supply the measured or proposed full spans, a tool-local direction and the
largest common scale to consider. This example preserves a 2:1 shoulder
to elbow play ratio and sizes for a 0.9 mrad pointing budget.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.backlash_sweep --waypoints "$pose_file" \
  --joint-backlash j2_shoulder .002 --joint-backlash j3_elbow .001 \
  --allowable-m .001 --pointing 1 0 0 .0009 --size-scale-up-to 2
rm "$pose_file"
```

Both joints rotate perpendicular to the tool X axis in this pose. Their
combined pointing bound at scale one is 1.5 mrad. The maximum scale meeting
the conservative angular bound is **0.6**. The resulting shoulder and elbow
full spans are **1.2 and 0.6 mrad**. A forward replay at those spans bounds
pointing error by **0.9 mrad**. The 1 mm position tolerance alone allows
a scale of **1.244585**.

For other geometries the sweep evaluates each joint's angular excursion
at every sampled pose and searches the monotone bound over the one-turn
span domain. See `axis_pointing.common_scale_sizing` for the scaled spans,
limiting condition and pose. `position_and_pointing_scale` takes the smaller
of the two qualified scales. This guarantees both tolerances in the rigid
kinematic model over the full specified play at those poses. A conservative
bound may exclude physically acceptable larger spans. Full-frame orientation
and elastic deflection require their own checks.

#### Size a replacement gearbox with the other joints fixed

In the preceding extended-arm command, replace `--size-scale-up-to 2` with
`--size-joint j2_shoulder`. The elbow retains 1 mrad full play, consuming
0.5 mrad of the 0.9 mrad pointing allowance. The shoulder can therefore
have at most **0.8 mrad full play** under the sizing bound. With these two
spans, a forward replay yields a pointing bound of **0.9 mrad** and a TCP
position bound of **0.443481 mm**. The supplied shoulder span still drives
the original forward report; sizing considers its replacement over 0 to
2π radians.

Increasing the fixed elbow span to 2 mrad consumes 1 mrad of pointing
budget even with a perfect shoulder. The `single_joint_sizing` record then
reports `fixed_play_bound_exceeds_limit` and a null maximum. For a general
pose this outcome means the conservative bound cannot qualify a replacement;
a measured flank excursion is separate evidence. The sizing record gives
the governing pose and bound for each configured position and pointing
limit. Full-frame rotation and elastic effects are outside this calculation.

To screen actual gearbox options, append
`--replacement-spans-rad .001 .0008 .0005 .0008` to the same
`--size-joint j2_shoulder` command. Each value is one candidate's
full output backlash in radians; the elbow stays fixed at 1 mrad.

| Shoulder full play | Observed tool X pointing error | Catalog verdict |
| ---: | ---: | --- |
| 0.5 mrad | 0.75 mrad | Within bounds |
| 0.8 mrad | 0.90 mrad | Within bounds |
| 1.0 mrad | 1.00 mrad | Observed exceedance |

The sorted, deduplicated `single_joint_sizing.catalog` entries include
a forward check and a witness for each configured criterion. A candidate
qualifies when all bounds meet their limits. A measured exceedance in any
criterion rejects it. If a bound exceeds the allowance but no sampled
configuration demonstrates an exceedance, the verdict is inconclusive.
The optional subdivision budget applies to each candidate's position
check. These forward catalog checks also apply the full-frame orientation
limit when supplied.

#### A shared position budget for tube bending and gearbox play

At 20 kg, gravity deflection and shoulder play can each satisfy a tool
position tolerance while the loaded mechanism exceeds it. This example
compares the 4 mm reference walls with 1.2 mm upper-arm and forearm walls,
keeping their outer dimensions and the shoulder gear unchanged.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload --waypoints "$pose_file" --target-kg 20 \
  --limits-nm 50 180 150 50 60 50 --compare-section upper_arm .08 .06 .0012 \
  --compare-section forearm .07 .05 .0012 --elastic-play-span j2_shoulder .001 \
  --elastic-play-limit-m .0008
rm "$pose_file"
```

| Wall | Elastic displacement | Rigid backlash bound | Combined upper bound | 0.8 mm allowance |
| --- | ---: | ---: | ---: | --- |
| 4.0 mm | 0.235845 mm | 0.300000 mm | 0.535845 mm | Within bound |
| 1.2 mm | 0.693647 mm | 0.300000 mm | 0.993647 mm | Modeled flank exceeds allowance |

At each nominal pose the screen adds the norm of the gravity-induced
tool-origin translation to a continuous rigid-play bound for that same
origin. It also adds the signed elastic vector to the displacement vector
at one sampled gearbox flank. At the negative shoulder flank, the thin-wall
example reaches **0.993647 mm**. A bound above tolerance without a modeled
exceedance yields an inconclusive result. The record is named
`elastic_backlash_budget` in each design's output.

This superposition holds the elastic response at the nominal pose as the
gears shift. It includes upper-arm and forearm bending, and adds joint twist
if stiffnesses are supplied. Axial strain, tube torsion, changes in gravity
load caused by the shifted geometry, contact and dynamics are excluded.
The bound applies to this superposed static model at the sampled poses.

#### Select tube gauges against the shared position budget

The wall selector applies the shared budget at every sampled pose, specified
wall undersize endpoint and requested reserve load. The original stress,
static torque and elastic displacement checks still apply. This example
offers the same three gauges for each tube at a 20 kg extended-arm load.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --waypoints "$pose_file" --target-kg 20 \
  --upper-walls-m .0012 .002 .004 --forearm-walls-m .0012 .002 .004 \
  --stress-limit-pa 30000000 --tool-limit-m .0008 --limits-nm 50 180 150 50 60 50 \
  --elastic-play-span j2_shoulder .001 --elastic-play-limit-m .0008
rm "$pose_file"
```

With the 0.8 mm shared allowance, the lightest qualified pair has **2 mm
walls on both links**, arm-link mass **1.589214 kg**, peak root normal
stress **9.421 MPa**, and combined position bound **0.731304 mm**.
Omitting both gear-play options selects 1.2 mm walls on both links at
**1.398741 kg**. That pair passes the 30 MPa stress limit, but a modeled
shoulder flank shifts the loaded tool by **0.993647 mm**.

The `governing_elastic_backlash` record identifies the load, endpoint and
pose with the largest combined bound. A candidate with an inconclusive
bound is ineligible and receives a separate tradeoff finding from one with
a modeled exceedance. The combined check uses the selected displacement
model, including joint compliance or tube torsion when requested, and the
nominal-pose superposition assumptions above. It qualifies the specified
load cases; inverse payload intervals retain their documented criteria.

#### Payload interval with a shared error allowance

Add `--elastic-play-capacity` to the wall selector to find the intersection
of the sampled joint torque, root normal stress, elastic displacement and
shared elastic-plus-backlash bounds over all nonnegative payload masses.
For example, run the preceding extended-arm command with just the 2 mm
stock pair and replace the six joint limits with 300 N·m each. Add
`--wall-undersize-m .0001 .0001 --elastic-play-capacity`. Keep the 1 mrad
shoulder full span, 30 MPa stress limit and both 0.8 mm position limits.

The resulting `wall_endpoint_elastic_play_payload_interval` is **0 to
22.163099 kg**. The upper witness is the extended pose with both walls at
1.9 mm. At that mass the elastic displacement is **0.500000 mm**, and
the rigid play bound contributes **0.300000 mm**. Replaying the forward
model 0.1 g below and above this mass brackets the 0.8 mm limit.

For each pose, the play bound is independent of load. Subtract it from the
shared allowance, then apply the remaining radius to the norm of the signed
elastic displacement vector from link self-weight, fixed tool and payload.
Intersecting the resulting mass intervals retains possible load cancellation.
A play bound above the shared allowance leaves no certified mass at that pose.
Other configured checks, such as buckling or allowable tool rotation, retain
their separate target and reserve verdicts. The result covers the sampled
poses and discrete manufacturing endpoints in the nominal-pose static model.

#### Select stock for a continuous payload service range

The wall selector accepts `--service-payload-range-kg MIN MAX`, an inclusive
interval of additional payload mass. The option calculates the shared
elastic/play payload interval for each candidate and requires coverage of
both boundaries. Since the intersection of the modeled static constraints
is an interval, every intermediate mass qualifies as well. The target and
optional reserve load continue to undergo any other configured checks.
By default the selector chooses the lightest eligible stock.

For the preceding 20 kg target, offer `--upper-walls-m .002 .003` and
`--forearm-walls-m .002 .003`, and request `--service-payload-range-kg 10 25`.
Retain the 0.1 mm undersizes, 300 N·m joint limits, 30 MPa stress limit,
0.8 mm position limits and 1 mrad shoulder play.

| Nominal upper / forearm wall | Arm-link mass | Certified upper payload | Covers 10 to 25 kg |
| --- | ---: | ---: | --- |
| 2 / 2 mm | 1.589214 kg | 22.163099 kg | No |
| 2 / 3 mm | 1.686406 kg | 24.978902 kg | No |
| **3 / 2 mm** | **1.723221 kg** | **27.923565 kg** | **Yes, selected** |
| 3 / 3 mm | 1.820413 kg | 32.534650 kg | Yes |

The 2 / 3 mm pair misses the requested upper mass by **21.098 g**. Its
`service_payload_range.uncovered` entry identifies the extended pose with
both walls reduced, where the shared elastic/play bound governs. Intervals
with a positive minimum also require the requested lower mass to lie inside
the certified range.

#### Additional payload capacity per stock choice

The same `--service-payload-range-kg 10 25` command returns
`service_payload_headroom_frontier`. It lists qualifying designs in order
of increasing nominal arm-link mass. A heavier option appears only if it
adds payload capacity above the requested upper mass. Equal mass and
capacity ties are retained. A specified mass budget also applies.

With 3 / 2 mm walls, the arm has **2.923565 kg** of modeled capacity above
25 kg. Changing the forearm to 3 mm adds **97.192 g** of arm-link mass and
raises that headroom to **7.534650 kg**, a **4.611085 kg** increase. Both
upper boundaries occur at the extended pose with both walls undersize.
Add `--link-mass-budget-kg 1.8` to retain only the first option. A null
extra payload denotes an unbounded upper interval within the modeled
criteria. The reported headroom uses the same torque, normal stress and
displacement criteria as the service interval. Other target/reserve checks
apply at their stated load cases.

#### One payload service window across named centers of mass

Run the preceding 10–25 kg service-range command with
`python -m projects.manipulator.payload_scenarios` and append
`--scenario centered 0 0 0 --scenario forward .08 0 0`. Each candidate
must cover the whole interval at both specified payload centers. The
candidate report includes each center's interval and their intersection
in `common_service_interval`, with the governing center, pose, wall
endpoint and physical constraint at each finite boundary.

For the 3 / 2 mm pair, moving the load 80 mm forward lowers the upper
limit from **27.923565 kg** to **23.365203 kg**, excluding the required
25 kg load. The 3 / 3 mm stock qualifies in both cases. Its common interval
is **0 to 27.398479 kg**; the centered case alone allows 32.534650 kg.
The common upper witness is the forward load at full extension with
both walls reduced to 2.9 mm, governed by combined elastic and gearbox
play displacement. The calculation checks the listed centers discretely.

#### A continuous line of possible payload centers

Add `--service-com-segment centered forward` to the preceding scenario
command. With 3 / 3 mm stock the modeled service checks cover **0 to
27.398479 kg at every center** between tool-local X = 0 and 80 mm.
The forward endpoint governs. For an independent midpoint replay, append
`--scenario midpoint .04 0 0`; its upper mass is **29.746484 kg**.

For any fixed mass in the endpoint interval and any one sampled pose,
moving the center along a straight line changes the gravity moment
affinely. Signed holding torques, signed root-corner normal stresses and
the linear elastic tool displacement vector therefore interpolate between
their endpoint values. Each signed limit defines a convex interval, and
the norm of an interpolated displacement is bounded by the larger endpoint
norm. The rigid gearbox displacement bound stays constant as the center
moves. Consequently every intermediate center satisfies these four checks
at that mass, including at each specified wall tolerance endpoint. The
`service_com_segment` result lists the covered checks explicitly. Separate
buckling, dynamic and collision checks have their own evaluation scopes.

#### Planar and volumetric center uncertainty

Use `--service-com-hull` with three to eight distinct named centers to
qualify all their convex combinations. In the preceding 3 / 3 mm example,
add `--scenario side 0 0 .06 --service-com-hull centered forward side`.
The three centers span a triangle in the tool X–Z plane. The full triangle
meets the four static service criteria up to **27.398479 kg**, governed by
the forward corner. As a separate check, add `--scenario inside .02 0 .015`:
this interior location alone admits **31.078157 kg**. To extend the model
to a tetrahedron, add `--scenario top 0 .04 0` and include `top` in
the hull list.

At fixed mass and sampled pose, nonnegative barycentric weights sum to
one, so the gravity wrench and linear elastic response at an interior
center are the same weighted combination of the generating responses.
Convex torque, root normal stress and elastic displacement limits are
preserved, including the position allowance reduced by constant rigid
backlash. `service_com_hull` records these four checks, generating
coordinates, dimension and governing interval witnesses. Points outside
the convex hull, additional checks, and unsampled robot poses are outside
this qualification.

#### Allowable travel of the payload center on selected stock

Use `--service-com-travel ORIGIN DX DY DZ` to size the allowable movement
from an accepted scenario along a tool-local vector in metres. For the
preceding extended-arm service case, use only `--scenario centered 0 0 0`,
fix the upper and forearm gauges at 3 and 2 mm, and add
`--service-com-travel centered .08 0 0`. Retain the 10–25 kg service range,
0.1 mm wall undersizes, 0.8 mm allowances and 1 mrad shoulder play.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload_scenarios --waypoints "$pose_file" \
  --scenario centered 0 0 0 --service-com-travel centered .08 0 0 \
  --target-kg 20 --service-payload-range-kg 10 25 --upper-walls-m .003 --forearm-walls-m .002 \
  --stress-limit-pa 30000000 --tool-limit-m .0008 --limits-nm 300 300 300 300 300 300 \
  --wall-undersize-m .0001 .0001 --elastic-play-span j2_shoulder .001 --elastic-play-limit-m .0008
rm "$pose_file"
```

The first **47.952881 mm** of the requested 80 mm forward travel qualify.
At that endpoint, the worst-case payload capacity is **25.000053 kg**.
At **47.954102 mm** it falls to **24.999987 kg**. With both walls undersize,
the shared position budget sets the upper mass. The travel threshold lies
in a **1.221 µm** bracket. This precision describes the numerical search;
manufacturing and material uncertainty require their own model inputs.

The calculation freezes the selected stock and checks the four service
criteria over the entire mass range. Feasible center positions form a convex
set for those checks. Starting from a qualified origin therefore permits
bisection along the specified straight line. If the full displacement
qualifies, the requested endpoint is returned directly. Otherwise 16
bisections preserve a qualified lower endpoint and an excluded upper sample.

#### Mass cost of a longer center-of-mass stroke

In the preceding 80 mm forward-travel command, offer `--forearm-walls-m .002 .003`
and add `--compare-com-travel`. Each stock pair that qualifies at every
named scenario is evaluated over the requested travel with the four static
service checks. The `mass_travel_frontier` lists nominal arm-link mass and
qualified stroke in order of increasing mass. A design dominated on these
two measures is omitted from the frontier; individual candidate records
retain their travel brackets.

With 3 mm upper-arm walls and a 10–25 kg service range, 2 mm forearm walls
give **47.952881 mm** qualified travel at **1.723221 kg**. A 3 mm forearm
gives the full **80 mm** at **1.820413 kg**. The additional **97.192 g** of
arm-link mass buys at least **32.045 mm** more usable stroke, accounting
for the lighter design's 1.221 µm bracket. For a requested stroke of only
40 mm, both qualify throughout and the lighter design dominates. The
comparison uses conservative qualified travel distances and leaves the
existing stock-selection objective in force.

#### Select and export stock for a minimum center stroke

Add `--min-com-travel-m .06` to the 80 mm forward-travel example to
require at least 60 mm while carrying every payload from 10 to 25 kg.
The selector evaluates the 60 mm endpoint directly. At every intervening
center the four static checks follow from convexity and the qualified
origin. The inverse travel bracket remains a separate diagnostic.

With a 3 mm upper-arm wall, the 2 mm forearm admits only **24.359334 kg**
at 60 mm. The **3 mm forearm** admits **28.524243 kg** and is selected.
Offering only the 2 mm forearm yields no qualifying stock. The candidate's
`required_com_travel` entry retains its endpoint capacity and governing
witness even when rejected. A successful `--export-selected` includes
the same required-stroke evidence in the qualification manifest. Other
scenario and stock constraints continue to apply in their documented scope.

#### Motor holding rating across the required stroke

For the preceding 3 / 3 mm stock and 60 mm minimum stroke, add
`--stroke-motor-hold --static-drive j2_shoulder -50 .8 --motor-standstill-rating-nm j2_shoulder 5`.
The 60 mm position requirement passes, but the shoulder motor requires
**5.361850 N·m** at the 25 kg service maximum, at full extension with both
walls nominal. The signed motor holding torque there is **−4.124500 N·m**
before the 1.3 torque margin. The 5 N·m motor falls short by **0.361850 N·m**.
Change the motor rating to 5.4 N·m to qualify the 3 / 3 mm stock.

The extra gate evaluates the two exact service masses at both ends of the
mandatory center stroke for every sampled pose and specified manufacturing
endpoint. Static holding torque is affine in mass for a fixed center and
affine in center for a fixed mass. Therefore its signed extremes on this
rectangle occur at a corner. The record includes signed demands, margin,
rating and governing witness for each rated motor and is carried in the CAD
qualification. Ratio and blocked torque transfer factor are fixed inputs.
Torque at speed, acceleration, thermal duty cycles and holding brakes need
separate checks.

#### Size a gearbox ratio for the mandatory stroke

In the 60 mm stroke motor example retain the 5 N·m rating. Add the following
arguments to compare available shoulder gearbox ratios.

```sh
--drive-speed-rad-s j2_shoulder 2 110 \
--stroke-ratio-candidate j2_shoulder 50 --stroke-ratio-candidate j2_shoulder 54 \
--stroke-ratio-candidate j2_shoulder 55 --stroke-ratio-candidate j2_shoulder 56
```

The required joint holding torque is **214.474013 N·m** including margin.
Dividing by the 5 N·m motor rating and the 0.8 blocked torque factor sets
the minimum reduction magnitude at **53.618503**. Requiring 2 rad/s
at the joint with a 110 rad/s motor limit sets the upper magnitude at
**55**. Ratios **54 and 55** qualify. Replacing the configured −50 ratio
with `--static-drive j2_shoulder -55 .8` requires **4.874409 N·m** at
standstill and reaches exactly 110 rad/s in the separate speed check.

The candidate list is diagnostic. The configured gearbox still determines
stock selection. Each rated axis's `stroke_ratio_catalog` provides its own
viable choices and governing holding-load witness, including when the
installed ratio fails. The input torque factor and modeled play are held
fixed across ratio alternatives. Torque available at speed requires a
separate motor-curve assessment.

#### Reserve torque and speed in the stroke ratio catalog

In the same 60 mm shoulder example, offer ratios 54, 54.5 and 55 using
`--stroke-ratio-candidate`. Add `--catalog-holding-headroom .01
--catalog-speed-headroom .005` to retain at least 1% of the 5 N·m motor
holding rating and 0.5% of the 110 rad/s speed limit.

| Ratio magnitude | Remaining holding torque | Remaining motor speed | Meets both reserves |
| ---: | ---: | ---: | --- |
| 54 | 0.035324 N·m | 2 rad/s | No, holding |
| **54.5** | **0.080871 N·m** | **1 rad/s** | Yes |
| 55 | 0.125591 N·m | 0 rad/s | No, speed |

The minimum required reserves are 0.05 N·m and 0.55 rad/s. Each
`candidate_demands` entry reports the absolute spare capacity, utilization
and separate pass flags. Margins filter the discrete catalog; the reported
continuous interval uses the original motor ratings. The same margin flags
apply to both shared and mandatory-stroke catalogs when both are requested.

#### Compare named gearboxes with different blocked torque factors

In the preceding 60 mm stroke command, substitute the following two
illustrative part specifications for the ratio-only catalog. Keep the
5 N·m motor, 2 rad/s joint speed, 110 rad/s speed limit and the 1% holding
and 0.5% speed reserves.

```sh
--stroke-gearbox-part j2_shoulder A 54.5 .78 \
--stroke-gearbox-part j2_shoulder B 54.5 .82
```

Both parts have a 54.5 reduction and require 109 rad/s. With the 0.78
blocked factor, A requires **5.045260 N·m** of motor holding torque.
With 0.82, B requires **4.799150 N·m** and leaves **0.200850 N·m**
unused. Only B satisfies both reserves. The `stroke_gearbox_parts`
record preserves both verdicts and the governing load witness. Use a
measured or specified static transfer factor for each actual gearbox.
The comparison holds the supplied output backlash fixed across parts.
The configured drive continues to control stock selection.

#### Check gearbox output holding torque across the stroke

A motor that meets its shaft rating can still overload the gearbox output.
In the preceding example, compare three illustrative 54.5:1 parts A, B
and C, each with blocked torque factor 0.82. Add the supplied ratings
`--stroke-part-output-rating-nm j2_shoulder A 210` and
`--stroke-part-output-rating-nm j2_shoulder B 220`. The required output
holding torque is **214.474013 N·m**, already including the design margin.

| Part | Symmetric output holding rating | Spare output torque | Output result |
| --- | ---: | ---: | --- |
| A | 210 N·m | −4.474013 N·m | Over rating |
| B | 220 N·m | 5.525987 N·m | Within rating |
| C | Unspecified | — | Unknown |

Once an output rating is supplied for any part on an axis, its viable
list requires both the motor checks and a verified output rating. Equality
qualifies. The missing rating on C is recorded as null. When no output
ratings are supplied on an axis, its original motor-only verdicts apply.
The output comparison uses the factored joint torque directly; no gearbox
ratio or transfer factor is applied a second time.

#### Compare gearbox backlash in the loaded stroke

For the 60 mm shoulder stroke, compare two 54.5:1 parts, both with blocked
factor 0.82. Add `--stroke-part-play-rad j2_shoulder A .002` and
`--stroke-part-play-rad j2_shoulder B .001`. These values specify the
**full output flank-to-flank span in radians**. Each replay replaces only
the candidate joint's play; every other modeled joint retains its supplied
span. The replay uses the original link geometry, gravity deflection,
0.8 mm shared position limit, poses and wall tolerance endpoints.

Part A (2 mrad) covers payloads up to **11.203214 kg** throughout the
stroke. Part B (1 mrad) covers up to **28.524243 kg**. Both satisfy the
motor checks, but only B covers the required 10–25 kg range. The
`service_with_part_play` entry identifies the limiting center, pose and
wall endpoint. Once this check is requested on an axis, missing part play
is unknown and cannot qualify. These are independent, one-part-at-a-time
substitutions. Structural, motor and optional gearbox output rating limits
keep their previous meanings.

#### Replay one gearbox assembly across the mandatory stroke

Two individually suitable gearboxes can exceed the shared position budget
when fitted together. In the 3 / 3 mm example, use a 60 mm mandatory stroke
and 10–25 kg service window. Replace the shoulder play baseline with
`--elastic-play-span j2_shoulder 0` and use these drive and catalog arguments:

```sh
--stroke-motor-hold \
--static-drive j2_shoulder -55 .82 --motor-standstill-rating-nm j2_shoulder 5 --drive-speed-rad-s j2_shoulder 2 110 \
--static-drive j3_elbow 55 .82 --motor-standstill-rating-nm j3_elbow 5 --drive-speed-rad-s j3_elbow 2 110 \
--stroke-gearbox-part j2_shoulder S 55 .82 --stroke-part-play-rad j2_shoulder S .001 \
--stroke-gearbox-part j3_elbow E 55 .82 --stroke-part-play-rad j3_elbow E .001 \
--stroke-assembly-part j2_shoulder S --stroke-assembly-part j3_elbow E
```

Shoulder S alone permits **28.524243 kg**; elbow E alone permits **34.096951
kg**. Both use a 1 mrad full output span. Applied simultaneously, their
modeled play and the loaded link deflection qualify only **16.775921 kg**.
The upper bound occurs at the end of the stroke, with both walls reduced.
Both motor checks pass. The joint position budget excludes the assembly.

The diagnostic accepts one explicitly named combination of two or three
different axes. Every selected part requires an explicit output play spec;
any other modeled axis keeps its configured play. The assembly result
includes its own service interval and the selected parts' motor, speed
and requested gearbox output rating verdicts. It appears under
`required_com_travel.motor_holding.gearbox_assembly`. The configured
drives and baseline play still determine stock selection.

#### Require the nominated assembly during stock selection

Add `--require-stroke-assembly` to require every candidate stock to pass
both its existing configured baseline and the nominated assembly replay.
Without the flag the replay is diagnostic. The additional gate evaluates
the nominated parts together across the mandatory stroke and service mass
range, using their supplied play, motor/speed limits and optional gearbox
output ratings. The nominal drives are still independently qualified.

In the preceding example reduce E's full output span to **0.4 mrad**,
retain S at **1 mrad**, offer `--upper-walls-m .003 .004` and keep the
forearm wall at 3 mm. Both pairs pass the baseline. The assembly permits
only **23.824914 kg** with 3 / 3 mm stock and **27.802831 kg** with
4 / 3 mm. Requiring the assembly therefore selects 4 / 3 mm for the
10–25 kg service window. Offering only 3 / 3 mm leaves no eligible design
and `--export-selected` writes no bundle. A successful bundle records
the nominated parts and the separate baseline and assembly stroke verdicts.
The CAD geometry represents the selected arm stock; the gearbox record
documents modeled specifications.

#### Size one assembly gearbox's allowable output play

In the 3 / 3 mm stock example with 1 mrad shoulder and elbow parts, add
`--size-stroke-part-play j3_elbow .001`. This holds the shoulder play
at 1 mrad and searches elbow full output spans up to 1 mrad for the 60 mm
stroke and 10–25 kg payload range.

An elbow full span of **0.299927 mrad** qualifies to **25.000607 kg**.
At **0.299988 mrad** the upper capacity falls to **24.999890 kg**.
For component specification, use the unrounded qualified value in
`gearbox_assembly.play_sizing.qualified_full_span_rad` or round downward.
The candidate gearbox's actual input specification remains unchanged.

The continuous chord bound is monotone as the adjustable full span increases
over the one-turn sizing domain. Fourteen bisections bracket the threshold
for the modeled position budget; both bracket intervals retain their stroke
and manufacturing witnesses. If the supplied ceiling qualifies it is
returned directly. If zero play cannot qualify, or an assembly drive check
fails independently of play, no qualifying play value is returned.

#### Specify equal output play on multiple assembly joints

In the same 3 / 3 mm stroke example replace the single-axis sizing flag
with `--size-common-stroke-play .001 j2_shoulder j3_elbow`. The first
argument is the maximum **full** output span in radians; the remaining
arguments identify two or three nominated axes that must share one value.
Any unlisted joint keeps its supplied play.

With the 60 mm stroke and 10–25 kg service range, applying **0.717041016
mrad per joint** gives an upper payload of **25.001356 kg**. At **0.717102051
mrad per joint** the upper payload drops to **24.999581 kg**. A common
component requirement of **0.7170 mrad full play or less** lies on the
qualified side in this model. The assembly's `common_play_sizing` record
contains both simultaneous replay intervals and their governing witnesses.

#### Include one-sided manufacturing allowance in gearbox selection

Use the 3 / 3 mm assembly example with both parts specified at **0.7 mrad**
nominal full output play. Add the following flags for parts supplied with
a one-sided **+0.05 mrad** play allowance on each axis.

```sh
--stroke-play-allowance-rad j2_shoulder S .00005 \
--stroke-play-allowance-rad j3_elbow E .00005 --require-stroke-assembly
```

At nominal dimensions the assembly's upper service payload is **25.496727
kg**. Applying both upper play allowances gives **0.75 mrad per joint** and
reduces that limit to **24.043259 kg**, excluding the 25 kg requirement.
Both calculations include the specified tube wall undersizes. In the
assembly record, `nominal_service_interval` describes nominal gearbox play
and `service_interval` describes the simultaneous upper play spans. The
latter controls the required-assembly verdict.

The allowances are increments in full output span, centered on the modeled
joint position. Omitted increments default to zero. The worst upper
spans bound all smaller allowed spans in the conservative chord model.
If inverse sizing is also requested, its output is an allowable **actual**
span, with the other joints held at their upper spans. Deduct the relevant
manufacturing allowance before specifying a nominal value.

#### Additional allowance for parts with different nominal play

Set shoulder S to **0.6 mrad** nominal and elbow E to **0.7 mrad** nominal.
Keep an existing **+0.02 mrad** shoulder allowance with
`--stroke-play-allowance-rad j2_shoulder S .00002`. On the same 3 / 3 mm,
60 mm stroke example, add
`--size-common-play-allowance .0002 j2_shoulder j3_elbow`.

The starting upper spans are **0.62 and 0.70 mrad**. Adding **0.064746094
mrad** to each produces a modeled upper capacity of **25.000282 kg**.
Adding **0.064758301 mrad** instead gives **24.999927 kg**. A shared
additional allowance of **0.0647 mrad** lies inside the qualified bracket.
This is an increment in each named axis's full span. Other axes stay at
their supplied upper spans, and the sizing result is diagnostic. Read
`common_additional_allowance_sizing` for the starting upper spans and
replay evidence at both bracket endpoints.

#### Compare arm mass with manufacturing allowance

In the preceding additional-allowance command, offer
`--upper-walls-m .003 .004` with `--forearm-walls-m .003`. The output
`mass_allowance_frontier` compares the qualified common increment per
axis among otherwise eligible designs. It reuses each stock pair's
computed bracket and limits the comparison to the requested search ceiling.

| Upper / forearm wall | Nominal arm-link mass | Qualified extra full play per axis |
| --- | ---: | ---: |
| 3 / 3 mm | 1.820413 kg | 0.064746 mrad |
| 4 / 3 mm | 1.950297 kg | 0.187976 mrad |

The additional **129.884 g** buys at least **0.123217 mrad** more allowance
on each nominated gearbox, comparing the heavier design's qualified value
with the lighter design's excluded bracket endpoint. Both capacity witnesses
occur at the 60 mm stroke end with both walls undersize. Designs with no
qualified allowance or a failed required gate are excluded. Exact ties
remain in the frontier. The existing stock selection objective still selects
the lightest eligible pair by default.

#### Select stock for a specified gearbox manufacturing allowance

Suppose both suppliers require another 0.100 mrad of full output play. The
shoulder already carries a 0.020 mrad allowance. Enter the **total one-sided
allowance** for each part as 0.120 and 0.100 mrad, respectively. With nominal
full spans of 0.600 and 0.700 mrad, the assembly must tolerate 0.720 and
0.800 mrad concurrently. Run the forward screen at these exact spans:

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload_scenarios \
  --scenario centered 0 0 0 --service-com-travel centered .08 0 0 --min-com-travel-m .06 \
  --service-payload-range-kg 10 25 --target-kg 20 --waypoints "$pose_file" \
  --upper-walls-m .003 .004 --forearm-walls-m .003 --wall-undersize-m .0001 .0001 \
  --stress-limit-pa 30000000 --tool-limit-m .0008 --limits-nm 300 300 300 300 300 300 \
  --elastic-play-span j2_shoulder 0 --elastic-play-limit-m .0008 --stroke-motor-hold \
  --static-drive j2_shoulder -55 .82 --motor-standstill-rating-nm j2_shoulder 5 \
  --drive-speed-rad-s j2_shoulder 2 110 --static-drive j3_elbow 55 .82 \
  --motor-standstill-rating-nm j3_elbow 5 --drive-speed-rad-s j3_elbow 2 110 \
  --stroke-gearbox-part j2_shoulder S 55 .82 --stroke-gearbox-part j3_elbow E 55 .82 \
  --stroke-part-play-rad j2_shoulder S .0006 --stroke-part-play-rad j3_elbow E .0007 \
  --stroke-assembly-part j2_shoulder S --stroke-assembly-part j3_elbow E \
  --stroke-play-allowance-rad j2_shoulder S .00012 --stroke-play-allowance-rad j3_elbow E .00010 \
  --require-stroke-assembly
```

Both wall pairs qualify at nominal gearbox play. At the specified upper play
spans, the 3/3 mm pair reaches **23.975474 kg**, below the 25 kg service
endpoint. The 4/3 mm pair reaches **27.978138 kg** and becomes the lightest
qualifying stock at **1.950297 kg**. Inspect each candidate's
`required_com_travel.motor_holding.gearbox_assembly.service_interval` for
the modeled payload bounds. Omitting `--require-stroke-assembly` keeps the
assembly check diagnostic and selects the 1.820413 kg pair.

For the command above, read `service_interval.upper_payload_headroom_kg`
beside `upper_witness` for each candidate. The signed difference between
the modeled upper bound and the requested 25 kg is **−1.024526 kg** for
3/3 mm and **+2.978138 kg** for 4/3 mm. In each case the combined elastic
displacement and backlash constraint governs at the 60 mm stroke endpoint
in the extended pose with both walls undersize. A positive upper margin
can coexist with an uncovered lower service endpoint or a failed drive
check. Use the assembly's `passes` field for the complete decision.
The margin is null for an empty interval or an unbounded upper end;
`feasible` distinguishes the two cases.

At each stock's limiting load in this example, `upper_witness.elastic_m`
is **0.421215 mm** and `backlash_bound_m` is **0.378785 mm**. Their sum
uses the full **0.800000 mm** displacement allowance. The play term is a
conservative bound on TCP motion relative to the nominal gearbox position.
The thicker upper link carries 4.002664 kg more before reaching the same
elastic displacement. These terms are reported when the combined limit
governs a finite payload boundary.

At the specified **25 kg service load**, read
`gearbox_assembly.service_interval.requested_upper_displacement`. The
forward calculation selects the largest combined bound among sampled
poses, wall thickness endpoints, and the two stroke centers.

| Upper / forearm wall | Elastic deflection | Gear play bound | Combined bound | Headroom to 0.800 mm |
| --- | ---: | ---: | ---: | ---: |
| 3 / 3 mm | 0.438960 mm | 0.378785 mm | 0.817745 mm | −0.017745 mm |
| 4 / 3 mm | 0.376916 mm | 0.378785 mm | 0.755700 mm | +0.044300 mm |

The additional millimetre of upper wall reduces the modeled deflection by
0.062045 mm at identical load. The rigid-chain play bound stays constant.
Both maxima occur in the extended pose at the 60 mm stroke endpoint with
both walls undersize. A negative margin measures how far the conservative
combined bound exceeds the allowance.

The same 25 kg evaluation reports `service_interval.requested_upper_root_stress`
for the peak absolute axial-plus-bending root normal stress. With a **30 MPa**
allowable, the 3/3 mm stock reaches **9.230782 MPa** at the upper-arm root,
leaving **20.769218 MPa**. Its governing wall case has a 2.9 mm upper wall
and a nominal 3.0 mm forearm. For the 4/3 mm stock the governing link shifts
to the forearm at **8.923266 MPa**, leaving **21.076734 MPa**. The reported
witness has a 4.0 mm upper wall and a 2.9 mm forearm. Both stress witnesses
occur at the extended pose and 60 mm stroke endpoint. The stress maximum is
selected separately from the displacement maximum over all sampled poses and
wall endpoints; the report gives one witness when multiple cases tie.

To compare signed corner stresses at 25 kg, append
`--root-tension-limit-pa 15000000 --root-compression-limit-pa 10000000`
to the stock-selection command above. These example allowables give the
following entries in `service_interval.requested_upper_directional_root_stress`:

| Upper / forearm wall | Tensile utilization | Compressive utilization | Governing corner and signed normal stress |
| --- | ---: | ---: | --- |
| 3 / 3 mm | 61.539% | 92.308% | Upper-arm root, −y/−z, −9.230782 MPa |
| 4 / 3 mm | 59.488% | 89.233% | Forearm root, −y/−z, −8.923266 MPa |

Compression governs both designs. The thicker upper wall leaves **1.076734 MPa**
of compressive headroom at the forearm. Each signed mode has its own worst
witness and uses its supplied allowable. The symmetric root stress ceiling
continues to apply independently. A zero allowable with positive demand
returns a failed check with null utilization.

The stroke motor report also includes `service_directional_root_stress`.
It compares both service masses at each stroke center, sampled joint pose
and wall endpoint. At a fixed configuration each root corner's signed
stress is affine in payload mass, so its tensile and compressive extrema
occur at the endpoints. The 10–25 kg example above has no reversing
corner cases; the 25 kg endpoint governs compression for both stock pairs.

For an offset load whose moment opposes the forearm's own weight, change
`--scenario centered 0 0 0` to `--scenario centered -.45 0 0` and use
`--service-payload-range-kg 0 5 --target-kg 5` with the same directional
allowables. For the 3/3 mm pair, 16 sampled corner cases change sign.
At the start of the stroke, the extended forearm's −y/−z root corner,
with its 2.9 mm undersize wall, goes from **−0.107613 MPa** at zero payload
to **+0.054890 MPa** at 5 kg. The zero crossing is **3.311118 kg**.
`largest_reversal` gives one maximum-swing witness. The count distinguishes
wall and stroke endpoints; a corner reaching zero without changing sign
does not count as a reversal.

For a repeated excursion between the same two payload masses, read
`service_directional_root_stress.maximum_corner_stress_range`. It pairs
stresses at the same pose, center of mass, wall geometry, link, and corner.
The range is the absolute difference of the two signed stresses; amplitude
is half the range and mean is their signed average.

The 10–25 kg directional-allowable command above yields the following
maximum-range witnesses, both in the extended pose at the 60 mm stroke
endpoint. The reported corners remain in compression throughout the load
excursion.

| Upper / forearm wall | Root and corner | At 10 kg | At 25 kg | Range | Amplitude | Mean |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 3 / 3 mm | Upper arm, −y/−z | −3.796883 MPa | −9.229336 MPa | 5.432453 MPa | 2.716227 MPa | −6.513109 MPa |
| 4 / 3 mm | Forearm, −y/−z | −3.633874 MPa | −8.923266 MPa | 5.289392 MPa | 2.644696 MPa | −6.278570 MPa |

These are quasi-static nominal root stresses for the prescribed load
excursion. Fatigue life requires additional material, detail, and load
history data.

#### Choose stock under a root stress range limit

Set an allowable for the full stress range between the two service loads.
This command uses the mandatory 60 mm center-of-mass stroke and compares
0.1 mm manufacturing undersize on each wall. It can run without drive
ratings or separate tensile and compressive allowables.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"extended":[0,0,0,0,0,0]}' > "$pose_file"
python -m projects.manipulator.payload_scenarios \
  --scenario centered 0 0 0 --service-com-travel centered .08 0 0 --min-com-travel-m .06 \
  --service-payload-range-kg 10 25 --target-kg 20 --waypoints "$pose_file" \
  --upper-walls-m .003 .004 --forearm-walls-m .003 --wall-undersize-m .0001 .0001 \
  --stress-limit-pa 30000000 --tool-limit-m .0008 --limits-nm 300 300 300 300 300 300 \
  --elastic-play-span j2_shoulder 0 --elastic-play-limit-m .0008 \
  --stroke-stress-range-limit-pa 5350000
```

The 3/3 mm pair exceeds the 5.35 MPa limit by **0.082453 MPa**. The
4/3 mm pair has **0.060608 MPa** of headroom and becomes the selected
stock. Each candidate records its signed margin and governing physical
corner in `required_com_travel.root_stress_range`. Equality qualifies.
The input is a designer-supplied limit on modeled quasi-static normal
stress range for this load excursion.

For the same command, `root_stress_range.range_limited_payload` answers
how far the payload can vary under the **stress range criterion alone**.
The calculation applies a unit payload without link or tool weight and
takes the largest absolute signed corner stress change per kilogram over
the stroke centers, poses and wall endpoints. Dividing the allowable range
by that sensitivity gives the maximum payload span. A zero sensitivity
gives an unbounded span (null). The calculation also applies when both
specified service masses are equal.

| Upper / forearm wall | Maximum sensitivity | Maximum span at 5.35 MPa | Upper mass from a 10 kg lower mass |
| --- | ---: | ---: | ---: |
| 3 / 3 mm | 0.362164 MPa/kg | 14.772332 kg | 24.772332 kg |
| 4 / 3 mm | 0.352626 MPa/kg | 15.171876 kg | 25.171876 kg |

The 3/3 mm stock needs a 0.227668 kg reduction in the requested upper
mass to satisfy this criterion. For a revised service interval, rerun the
stock selection to evaluate displacement, absolute stress, torque and
any nominated drives at the new loads.

#### Intersect the stress range and static payload limits

For the nominated-gearbox command above, keep the directional limits
`--root-tension-limit-pa 15000000 --root-compression-limit-pa 10000000`
and add `--stroke-stress-range-limit-pa 5350000`. At the fixed 60 mm
stroke, `required_com_travel.root_stress_range.continuous_service` gives
two continuous intervals anchored at the requested 10 kg lower mass.

| Upper / forearm wall | Baseline upper mass | Upper mass with nominated assembly | Governing assembly-inclusive constraint |
| --- | ---: | ---: | --- |
| 3 / 3 mm | 24.772332 kg | 23.975474 kg | Combined elastic displacement and gearbox play |
| 4 / 3 mm | 25.171876 kg | 25.171876 kg | Root stress range |

Each result intersects the stress range bound with the baseline static
holding torque, root normal stress and tool displacement intervals at the
stroke centers. The assembly-inclusive result also applies the interval for
the nominated gear play, including its specified allowances. If any interval
excludes the starting mass, `lower_covered` is false and
`blocking_intervals` identifies it. With a covered lower mass, a null upper
mass means the modeled interval has no finite upper end. Motor ratings,
gearbox output ratings, speed checks and other point-load gates retain their
separate verdicts for the originally requested service masses. Rerun them
before adopting a revised upper mass.

#### Replay the drives at the computed upper mass

Use the preceding nominated-assembly command with the **4/3 mm** stock.
Set `--upper-walls-m .004`, replace the shoulder motor rating with
`--motor-standstill-rating-nm j2_shoulder 4.77`, and add
`--stroke-part-output-rating-nm j2_shoulder S 215`. Keep
`--require-stroke-assembly`. These are illustrative shaft and gearbox
output ratings. Save the 10–25 kg result as `rated.json`, then extract
the assembly-inclusive upper mass without rounding:

```sh
upper_kg=$(jq -er '.selected.required_com_travel.root_stress_range.continuous_service.baseline_and_gearbox_assembly.upper_payload_kg' rated.json)
```

Repeat the identical command with `--service-payload-range-kg 10 "$upper_kg"`.
The replay evaluates **both** endpoint masses at both stroke centers and
all configured wall and pose cases. Read the shoulder gear candidate in
`candidates[0].required_com_travel.motor_holding.joints.j2_shoulder.stroke_gearbox_parts`,
which remains available when no stock qualifies.

| Upper service mass | Required shoulder output | Required motor holding torque | Result |
| --- | ---: | ---: | --- |
| 25 kg | 214.633833 N·m | 4.759065 N·m | Both ratings pass |
| 25.1718763838472 kg | 216.080020 N·m | 4.791131 N·m | Both ratings exceeded |

At the calculated structural upper mass the gearbox exceeds its output
rating by **1.080020 N·m**, and the motor exceeds its standstill rating
by **0.021131 N·m**. The independent speed requirement still passes.
This replay checks the proposed service range; finding the largest
drive-qualified mass would require a further sizing calculation.

#### Size the holding drives for the payload excursion

Add `--size-stroke-drive-payload` to the preceding **10–25 kg** command
with the 4.77 N·m shoulder motor and 215 N·m gearbox. Read
`required_com_travel.drive_payload_sizing` on the 4/3 mm candidate.
The search fixes the lower mass at 10 kg and uses the assembly-inclusive
25.1718763838472 kg structural upper bound as its ceiling.

| Forward replay | Upper payload | Shoulder gearbox output | Shoulder motor | Stock selection |
| --- | ---: | ---: | ---: | --- |
| Qualified | 25.043507159987897 kg | 214.999907 N·m | 4.767182 N·m | Selected |
| Excluded | 25.043521629016738 kg | 215.000029 N·m | 4.767185 N·m | Rejected |

The approximately **0.0145 g** bracket isolates the shoulder gearbox
rating. Replacing the upper service mass with either value reproduces the
corresponding selection. Each probe solves signed static gravity torques
at the two stroke centers, sampled poses and wall endpoints. At a fixed
case the torque is affine in mass, so two passing endpoints bound the
intermediate loads. The check includes configured baseline motor ratings,
specified speeds, nominated motor ratings and headroom, and supplied
gearbox output ratings. An unqualified starting mass stops the search;
a finite structural upper mass is required. Stock selection still uses
the originally specified service range. Replay other configured point
checks at the qualified mass when adopting the result.

#### Size holding ratings for a payload with capacity in reserve

In the 4/3 mm nominated-assembly command, use
`--service-payload-range-kg 10 25.17 --size-stroke-holding-ratings .10`.
This operating point is inside the independently calculated structural
interval. The inverse screen reports the minimum rated torque such that
the factored holding demand uses at most 90% of the rating. It considers
both service masses, stroke centers, joint poses and wall endpoints. The
specified ratio and static torque transfer factor map output demand to
motor shaft demand. If a larger catalog motor holding reserve is already
configured, that reserve applies to the motor.

The 4.77 N·m shoulder motor needs **5.323090205 N·m** and the 215 N·m
shoulder gearbox needs **240.071368243 N·m** for the stated reserve.
The extended 25.17 kg case at the 60 mm stroke endpoint governs both.
For a forward replay, retain the sizing option, replace the shoulder motor
rating with `--motor-standstill-rating-nm j2_shoulder 5.324`, set
`--stroke-part-output-rating-nm j2_shoulder S 240.09`, and supply
`--stroke-part-output-rating-nm j3_elbow E 169`. The stock now qualifies
and both axes meet the requested reserve. The reserve calculation is
diagnostic; inspect `gearbox_assembly.holding_rating_sizing.joints` for
the two reserve verdicts per axis. An omitted gearbox rating leaves its
verdict null and still reports the required rating.

To use the reserve in stock selection, add `--require-stroke-rating-reserve`
alongside `--size-stroke-holding-ratings .10`. This also requires the
nominated assembly to pass its configured checks. Each nominated joint must
have both a qualifying motor rating and a supplied qualifying gearbox output
rating. The required values themselves qualify at equality.

At 25.17 kg, use a 5 N·m shoulder motor, a 230 N·m shoulder gearbox and
omit the elbow gearbox output rating. The nominal assembly passes. The
reserve gate rejects this stock and reports `motor_reserve` and
`gearbox_output_reserve` for the shoulder, plus `gearbox_output_missing`
for the elbow. Restore the 5.324 N·m shoulder motor, 240.09 N·m shoulder
gearbox and 169 N·m elbow gearbox to qualify the 4/3 mm stock. Inspect
`required_com_travel.holding_rating_reserve` for the verdict and failed
axes. When drive-payload sizing is also requested, its upper-load search
applies the same reserve requirements.

The same 25.17 kg calculation reports the maximum common unused fraction
of the nominated motor and gearbox holding ratings in
`holding_rating_sizing.achievable_common_reserve`. With the upgraded
ratings above, the 240.09 N·m shoulder gearbox limits the assembly to
**10.00698429%** common reserve. Its 5.324 N·m motor has more headroom.
The calculation takes the minimum of `1 − demand/rating` over every
nominated motor and gearbox output. Read `limiting` for all exact ties
and the corresponding joint entry for the governing pose.

A fraction in [0, 1) is rounded downward for direct reuse with the reserve
gate. A value of 1 means every modeled holding demand is zero.
A negative fraction quantifies overload. An omitted gearbox output
rating leaves the assembly-wide fraction unknown and the report lists
the unrated joints. Speed, displacement, and other stock checks retain
their independent verdicts.

#### Compare each root corner before and after thinning

```sh
python -m projects.manipulator.payload --target-kg 20 \
  --limits-nm 300 300 300 300 300 300 \
  --compare-section forearm .07 .05 .002 --compare-structural-response
```

Reducing only the forearm wall from 4 to 2 mm removes **190.850 g**.
At the same 20 kg load, the extended forearm's −y/−z corner changes
from −4.782193 to −8.682624 MPa. Its compressive stress magnitude rises
**3.900431 MPa**. Bending displacement at the tool origin in the extended
pose rises from **0.235845 to 0.304763 mm**, an increase of **0.068918 mm**.

`paired_structural_response` compares corresponding section corners at
the same sampled pose and returns the greatest candidate-minus-baseline
change in absolute root normal stress for each link. If every sampled
corner improves, the reported delta is the smallest reduction in magnitude.
For the unchanged upper arm in this example, even that case drops by
**0.018372 MPa** as the lighter forearm reduces its load. The tool result
compares bending displacement magnitudes at the same pose and includes
tube-end rotation acting on the rigid tool offset. Joint compliance and
gear play have separate results.

#### Select 2, 3 or 4 mm forearm stock under a structural change budget

A qualified starting design can also have an allowable change for a
weight-reduction study. The catalog selector checks the absolute loads
and then compares each candidate with the nominal starting sections at
identical poses and payloads. The two additional limits below are 2 MPa
of root stress magnitude increase and 0.040 mm of tool bending increase.

```sh
python -m projects.manipulator.wall_sizing --upper-walls-m .004 \
  --forearm-walls-m .002 .003 .004 --target-kg 20 --limits-nm 300 300 300 300 300 300 \
  --stress-limit-pa 9000000 --tool-limit-m .00032 --paired-increase-limits 2000000 .00004
```

| Forearm wall | Arm-link mass | Maximum absolute root stress | Tool bending | Largest same-corner stress increase | Largest same-pose bending increase |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2 mm | 1.853105 kg | 8.682624 MPa | 0.304763 mm | 3.900431 MPa | 0.068918 mm |
| 3 mm | 1.950297 kg | 6.074796 MPa | 0.258605 mm | 1.292603 MPa | 0.022760 mm |
| 4 mm | 2.043955 kg | 5.144381 MPa | 0.235845 mm | 0 | 0 |

All three satisfy the 9 MPa and 0.320 mm absolute limits. The paired
budgets reject 2 mm and select **3 mm**, saving **93.658 g** relative
to the starting design. The 2 and 3 mm stress increases occur at the
extended forearm root's −y/−z corner; the global absolute baseline peak
can occur on another link. Each point's `paired_increase_checks` records
its witnesses. If extra payload or manufacturing undersize is specified,
the same budgets apply separately at each evaluated load and wall endpoint.

#### Apply the change budget over the service payload interval

To qualify the 3 mm forearm over **10–35 kg**, use the previous selector
command with `--service-payload-range-kg 10 35 --elastic-play-span j2_shoulder 0
--elastic-play-limit-m .001`. Set the absolute limits to
`--stress-limit-pa 20000000 --tool-limit-m .001 --limits-nm 500 500 500 500 500 500`
to isolate the paired change decision. Keep the 20 kg design point and the
2 MPa / 0.040 mm increase limits.

The 3 mm forearm passes at 20 kg. At 35 kg its forearm stress magnitude
increases by **2.248578 MPa** and its tool bending increases by
**0.039799 mm**. The stress criterion excludes it; **4 mm** is the lightest
eligible candidate in this catalog. Each stock's
`service_payload_range.paired_increase_check` reports the result at its
specified load center, sampled poses and discrete wall endpoints.

Root stress comparisons include both service masses and every interior
zero of the baseline signed corner stress. These sites give the exact
maximum of the piecewise-linear increase in stress magnitude. For bending,
the norm of the candidate-minus-reference displacement vector bounds the
increase in their magnitudes. The vector is affine in payload mass, so the
maximum of this conservative bound occurs at an endpoint. An observed
exceedance and an inconclusive bending bound both exclude the stock and
have distinct status values. The existing absolute-load payload interval
retains its separate scope.

#### Refine an inconclusive bending bound

An eccentric payload can change the direction of tool deflection as well as
its magnitude. In this example the initial vector-difference bound is
**41.968509 µm**, just above a **41.930 µm** change budget. One subdivision
tightens the bound to **41.882318 µm**, qualifying the 3 mm forearm.

```sh
pose_file=$(mktemp)
printf '%s\n' '{"bent":[0,0.5,-1,0,0.5,0]}' > "$pose_file"
python -m projects.manipulator.wall_sizing --upper-walls-m .004 --forearm-walls-m .003 \
  --target-kg 20 --limits-nm 600 600 600 600 600 600 --stress-limit-pa 30000000 \
  --tool-limit-m .002 --payload-com-m .05 .12 0 --waypoints "$pose_file" \
  --service-payload-range-kg 10 35 --elastic-play-span j2_shoulder 0 --elastic-play-limit-m .002 \
  --paired-increase-limits 5000000 .00004193 --paired-bending-depth 3
```

Depth zero retains the original bound. Depths 1–10 bisect unresolved mass
intervals and evaluate the two affine displacement vectors at each midpoint.
On each half, projecting the reference vector onto a fixed unit direction
gives a lower bound on its magnitude. Subtracting that projection from the
candidate magnitude gives a convex upper envelope whose maximum occurs at
an endpoint. A computed midpoint exceedance records its payload; an unresolved
interval at the depth cap keeps the `inconclusive_bending_bound` status.
The example's largest remaining upper bound covers **22.5–35 kg**.

#### Carry the paired acceptance record into CAD and URDF

Append `--export-selected ./qualified-forearm` to the 10–35 kg eccentric
load command above, using a new destination directory. Open
`qualified-forearm/manifest.json` beside `forearm.step`, `upper_arm.step`
and `arm.urdf`. The `paired_structural_qualification` record identifies
the nominal selected gauges and mass, reference walls, two change limits,
poses, load centers, wall undersizes, and point-load witnesses. With a
requested service range it also retains the refinement depth, midpoint
count, calculated bending change, continuous bound and stress witness.

For the 3 mm forearm, the nominal starting wall is 4 mm, the bend limit
is 41.930 µm, and the recorded continuous bound is 41.882318 µm. The CAD
solids describe the nominal selected stock; undersize cases in the report
are modeled acceptance conditions. Multi-center exports store this record
under each named load center in `payload_scenario_qualification.cases`.

#### Audit the hollow-link inertia after handoff

After exporting the bundle above, run the following from the repository root:

```sh
python -m projects.manipulator.wall_export ./qualified-forearm
```

This read-only check reloads each tube STEP and its current URDF inertial
entry. It compares all six centroidal tensor components, center of mass
and mass, then independently checks the measurements against the nominal
rectangular tube dimensions and declared material density in the manifest.
When paired structural evidence is present, its selected walls must also
match the part records. The same nominal-geometry checks run before a new
export is published.

For the 3 mm forearm, the measured mass is **0.302179098 kg** and axial
inertia is **0.000328166501 kg·m²**. A solid outer envelope with that
same mass would have axial inertia **0.000186344 kg·m²**. The outer-box
visual and collision representations do not enter this mass-property check.
The command exits nonzero for a mismatch and leaves the bundle untouched.

#### Compare elbow startup torque for 3 and 4 mm forearms

```sh
python -m projects.manipulator.startup_torque --pose-rad 0 0 0 0 0 0 \
  --joint j3_elbow --acceleration-rad-s2 4 --payload-kg 20 --ratio 55 \
  --compare-section forearm .07 .05 .003
```

At zero joint speed, command +4 rad/s² at the elbow and hold the other
five axes at zero acceleration. The 20 kg point payload sits at the tool
origin. The arm is rigid and uniform-density; the six link inertia tensors
come from their hollow sections. For joint i the accelerating load inertia
is the diagonal entry of the link mass matrix plus the point-payload
contribution. Its entire column times the signed acceleration gives the
six inertial output torques, including the reactions needed to hold the
other axes. Add gravity torque at the same pose for the physical output
demand.

| Forearm wall | Elbow load inertia | Motor-reflected load inertia, 55:1 | Gravity torque | Acceleration torque | Required elbow output |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 mm | 3.351474 kg·m² | 0.001107925 kg·m² | 81.299830 N·m | 13.405895 N·m | 94.705725 N·m |
| 3 mm | 3.350563 kg·m² | 0.001107624 kg·m² | 81.223845 N·m | 13.402251 N·m | 94.626096 N·m |

The thinner tube reduces elbow startup demand by **0.079629 N·m**.
The shoulder still needs **19.797636 N·m** of inertial reaction in addition
to gravity with the 3 mm forearm. Reversing the acceleration reverses the
inertial terms. The reflected value divides load inertia by reduction
squared. This instantaneous model excludes motor rotor and gear inertia,
transmission loss, friction, compliance and drive safety factors.

Add `--limits-nm 30 141 95 20 50 20` to the elbow startup command to
compute the signed acceleration interval allowed by all six output ratings.
For output j the point check is |gⱼ + Mⱼᵢ α| ≤ Tⱼ. The search includes
reaction torque on joints commanded to stay at zero acceleration.

| Forearm wall | Most negative acceleration | Most positive acceleration | Requested +4 rad/s² |
| --- | ---: | ---: | --- |
| 4 mm | −52.603675 rad/s² | +3.993220 rad/s² | Exceeds shoulder limit |
| 3 mm | −52.595296 rad/s² | +4.046337 rad/s² | Passes |

For both designs the elbow's 95 N·m output rating sets the negative bound.
The shoulder's 141 N·m rating sets the positive bound. These are
instantaneous feasible accelerations in the specified pose. An interval
excluding zero can still satisfy the ratings through signed inertial
cancellation; `static_holding_passes` reports the independent holding
condition. A gravity overload on a zero-coupling axis excludes every
acceleration and appears in `constant_overloads`.

#### Include an eccentric point payload in the startup case

```sh
python -m projects.manipulator.startup_torque --pose-rad 0 .5 -1 .2 .5 .3 \
  --joint j3_elbow --acceleration-rad-s2 4 --payload-kg 20 --payload-com-m .08 .04 .02 \
  --compare-section forearm .07 .05 .003 --limits-nm 30 141 95 20 50 20
```

The three offset components are metres in the final tool frame; omitting
them places the mass at its origin. At this bent pose the offset payload
center is (0.621938, 0.149021, 0.058898) m in world coordinates. Its
point Jacobian determines both the gravitational moment and the payload
contribution to the joint mass matrix. The payload has no independent
rotational inertia in this model.

| 3 mm forearm, same 20 kg payload | Elbow gravity torque | Elbow acceleration torque at +4 rad/s² | Elbow output | Highest permitted positive elbow acceleration |
| --- | ---: | ---: | ---: | ---: |
| Tool origin | 75.025411 N·m | 12.602761 N·m | 87.628172 N·m | 6.339750 rad/s² |
| Tool-local (0.08, 0.04, 0.02) m | 90.013266 N·m | 17.230290 N·m | 107.243555 N·m | 1.157667 rad/s² |

Both configurations can hold the static load. At +4 rad/s² the offset
payload exceeds the 95 N·m elbow and 141 N·m shoulder ratings; the
centered payload passes all six. The elbow rating sets the positive
acceleration boundary in both cases.

With six output ratings, the same startup command returns
`payload_interval` for each design. This inverse calculation fixes the
specified signed acceleration, pose and tool-local payload center. Each
joint's holding-plus-acceleration torque is affine in payload mass. The
intersection of the six rated torque intervals with nonnegative mass
gives the allowable payload range.

In the eccentric +4 rad/s² example, the 4 mm forearm carries **0 to
17.673085 kg** and the 3 mm forearm carries **0 to 17.686375 kg** at
startup. The elbow reaches its 95 N·m output rating at both upper
boundaries. The 20 kg target exceeds both ranges. The limits apply to
this instantaneous operating point and the six supplied torque ratings.

A positive minimum can occur when the payload opposes the bare-arm
torque. For example, use `--pose-rad 0 0 0 0 0 0 --payload-com-m -.8 0 0
--limits-nm 300 2 300 300 300 300` with the same joint and acceleration.
For the reference tubes, the signed shoulder torque passes through its
+2 and −2 N·m limits at **1.104875 kg** and **3.533682 kg**, respectively.
A joint with mass-independent excessive torque excludes the full range.

#### Size joint output ratings for an acceleration interval

Append `--size-acceleration-range -4 4 --rating-reserve .10` to the bent,
20 kg eccentric startup command above. For each axis the largest magnitude
of its affine output torque occurs at an endpoint. The required symmetric
rating is that magnitude divided by 0.90, rounded upward. The independently
reported single-acceleration and payload intervals use the supplied ratings.

| Axis requiring an upgrade, 3 mm forearm | Current rating | Minimum rating (N·m, rounded up) | Increase (N·m, rounded up) |
| --- | ---: | ---: | ---: |
| Shoulder | 141 N·m | 164.036 | 23.036 |
| Elbow | 95 N·m | 119.160 | 24.160 |
| Wrist pitch | 50 N·m | 61.296 | 11.296 |

All three are governed by +4 rad/s² at this pose. Even though only the elbow
accelerates, the wrist drive must counter both gravity and the inertial
reaction. Replaying with `--limits-nm 30 164.036 119.160 20 61.296 20`
qualifies all six axes with 10% unused rated torque throughout −4 to +4 rad/s².
The `candidate.output_rating_sizing` record includes both signed endpoint
torques and any tied governing endpoints. This is output-side sizing for a
single instantaneous pose; continuous duty and motor speed are separate checks.

#### Compare elbow gear ratios including rotor acceleration

Add `--motor-ratios 35 55 100 --rotor-inertia-kg-m2 .008` to the 20 kg
eccentric, −4 to +4 rad/s² startup rating command. The example rotor
inertia is specified at the motor shaft. For each positive ratio N, motor
torque at the accelerating joint is the signed sum
τ_motor = τ_output / N + J_rotor N α. The other five joints retain their
rigid-arm output torque reports. This local motor model assumes an ideal
gear, zero initial speed and a fixed rotor axis relative to its housing.
Gear inertia, losses and moving rotor-housing coupling are excluded.

| Ratio | Referred load at +4 | Rotor torque at +4 | Peak absolute motor torque | Minimum rating with 10% reserve (rounded up) |
| --- | ---: | ---: | ---: | ---: |
| 35:1 | 3.064102 N·m | 1.120000 N·m | 4.184102 N·m | 4.650 N·m |
| 55:1 | 1.949883 N·m | 1.760000 N·m | 3.709883 N·m | 4.123 N·m |
| 100:1 | 1.072436 N·m | 3.200000 N·m | 4.272436 N·m | 4.748 N·m |

For the 3 mm forearm, **55:1** has the lowest peak among these three. At
−4 rad/s² its 1.323327 N·m referred output load combines with −1.760000
N·m of rotor torque for **−0.436673 N·m** at the shaft. Speed capability,
continuous duty and torque-speed ratings require a separate motion case.

#### Screen those ratios against a specified motor

Append `--motor-rating-nm 4.7 --motor-speed-check-rad-s 2 100` to the
eccentric 20 kg ratio comparison above. The first check compares startup
shaft demand with the specified torque rating, retaining the 10% unused
rating fraction. The second checks whether a joint speed of 2 rad/s can
be reached within the 100 rad/s motor speed cap, using motor speed = ratio
× joint speed. It is an independent kinematic requirement; the startup
torque is evaluated at zero speed.

| Ratio | Minimum startup rating with reserve | Required motor speed | Verdict |
| --- | ---: | ---: | --- |
| 35:1 | 4.649002 N·m | 70 rad/s | Pass |
| 55:1 | 4.122092 N·m | 110 rad/s | Speed exceeded |
| 100:1 | 4.747151 N·m | 200 rad/s | Torque and speed exceeded |

Only **35:1** survives. Reducing the rating to 4.3 N·m leaves
`feasible_ratios` empty. Each failed row identifies the violated checks;
its endpoint readings show the acceleration governing shaft torque.
Loaded torque available at operating speed requires a motor torque-speed
curve and a trajectory.

#### Check sensitivity to transmission losses at startup

Append `--startup-transmission .85 .75 .8` to the 4.7 N·m, 2/100 rad/s
motor screening example. The values are illustrative driving efficiency,
backdriving efficiency and a separately specified holding torque transfer
factor. At the instant of rest power is zero. For nonzero acceleration we
evaluate the limiting moving demand immediately after startup, when joint
velocity has the sign of the commanded acceleration. Positive output power
divides referred load torque by driving efficiency; negative output power
multiplies it by backdriving efficiency. The directly accelerated motor rotor
retains its signed torque in either direction. At zero commanded acceleration,
load torque is divided by the holding factor and reduction ratio.

The peak calculation includes the zero-acceleration holding case whenever
it lies in the requested range. Moving shaft torque increases monotonically
with acceleration on each moving branch, and the holding demand can set a
separate maximum. The model describes two specified moving efficiencies
and a blocked torque factor; breakaway friction, backlash take-up and
thermal dissipation are outside its scope.

With these factors the 35:1 candidate now needs **5.249806 N·m** including
10% reserve, exceeding the 4.7 N·m rating. The 55:1 candidate needs
**4.504422 N·m** but exceeds the speed limit; 100:1 exceeds both limits.
At 55:1 the shaft torque is **−0.767505 N·m** at −4 rad/s²,
**+4.053980 N·m** at +4 rad/s² and **+2.045756 N·m** for static holding.
Removing the option restores the ideal transmission calculation.

#### Restore a feasible ratio by changing one motor specification

With both motor checks supplied, `accelerating_motor.single_limit_upgrades`
reports the smallest increase in each limit that can recover a catalog
ratio while keeping the other limit fixed. In the 20 kg loss example, the
4.7 N·m and 100 rad/s motor admits no ratio. Two independent changes work:

| Specification changed | Minimum new limit | Increase | Qualifying ratio |
| --- | ---: | ---: | ---: |
| Motor torque rating, speed cap fixed at 100 rad/s | 5.249805989605319 N·m | 0.549806 N·m | 35:1 |
| Motor speed cap, torque rating fixed at 4.7 N·m | 110 rad/s | 10 rad/s | 55:1 |

Replay the preceding command with either `--motor-rating-nm 5.249805989605319`
or `--motor-speed-check-rad-s 2 110`, changing one at a time. The torque
option retains the 10% reserve. If every ratio already fails the constraint
being held fixed, that option reports `no_single_limit_solution`. If any
ratio qualifies with today's limits, the increase is zero.

#### Check loaded shaft torque at one running speed

At the bent pose below, the elbow turns at +2 rad/s while the other joints
hold position. The eccentric 20 kg point mass therefore accelerates toward
the elbow axis even though all joint accelerations are zero. The model
adds that force and the arm's velocity-dependent rigid-body loads to gravity.

```sh
python -m projects.manipulator.startup_torque --pose-rad 0 .5 -1 .2 .5 .3 \
  --joint j3_elbow --acceleration-rad-s2 4 --payload-kg 20 \
  --payload-com-m .08 .04 .02 --compare-section forearm .07 .05 .003 \
  --ratio 55 --running-point 2 2.1 --rating-reserve .1 --startup-transmission .85 .75 .8
```

For the 3 mm forearm, `candidate.running_point` gives 90.0133 N·m at
the elbow and 129.6018 N·m at the stationary shoulder, including 4.7054 N·m
of velocity-dependent shoulder load. At +110 rad/s, the motor supplies
1.92542 N·m using 85% driving efficiency. Leaving 10% of available torque
unused requires 2.139353 N·m. The illustrative 2.1 N·m operating-point
rating falls short by 0.03935 N·m. Replacing it with 2.14 N·m passes.

Supply available shaft torque for the resulting signed speed, power direction
and duty from the selected motor/drive data. Reversing the speed can put
the drive in braking. The single-point verdict covers the chosen shaft only.
The startup acceleration applies to the separate startup report. Friction,
motor temperature, and performance elsewhere on a trajectory require separate data.

#### Rate the five stationary joints during elbow motion

In the preceding command use `--running-point 2 2.14` and append
`--limits-nm 10 140 110 15 60 10`. These are symmetric output torque
ratings in joint order, independent of the moving elbow motor's shaft
rating. The 10% reserve applies to both checks. Each running-point joint
row reports signed gravity, signed velocity-dependent load, their sum,
and available rating minus the minimum rating needed with reserve.

The motor passes at 110 rad/s. The stationary shoulder carries
+124.89645 N·m of gravity torque and +4.70540 N·m of velocity-dependent
torque. Its +129.60185 N·m demand requires a rating of 144.002054 N·m
with reserve. Only the shoulder fails, by 4.002054 N·m. Change the
second rating to 145 N·m and `shaft_and_output_ratings_pass` becomes
true. This verdict covers the supplied pose and speed. The separate
startup report covers the specified acceleration.

#### Find the admissible constant speed at that pose

The same command with the 140 N·m shoulder also reports
`candidate.running_point.output_speed_interval`. For one moving joint,
every output torque is affine in squared speed. Intersecting all six
reserved output limits gives an elbow speed magnitude from zero through
**0.9685621814389611 rad/s**, with the stationary shoulder setting the
upper bound. Replaying either sign of that speed passes the output checks.
At 0.97 rad/s the shoulder reaches 126.00328 N·m, above its 126 N·m
working limit. In other poses a velocity-dependent reaction can relieve
gravity load, giving a positive lower speed bound. A null upper bound on a
feasible interval means the specified output ratings impose no ceiling.

This interval covers joint output torque at one pose. Check motor shaft
torque using availability at each actual motor speed. Travel limits,
acceleration to speed, friction and thermal duty require separate checks.

#### Accelerate an elbow that is already moving

```sh
python -m projects.manipulator.startup_torque --pose-rad 0 .5 -1 .2 .5 .3 \
  --joint j3_elbow --output-speed-rad-s 2 --acceleration-rad-s2 4 --payload-kg 20 \
  --payload-com-m .08 .04 .02 --compare-section forearm .07 .05 .003 \
  --rating-reserve .1 --limits-nm 10 145 110 15 65 15
```

At this instant the 3 mm forearm's elbow is moving at +2 rad/s with
+4 rad/s² acceleration. The other joints hold their coordinates.
In `candidate.output_motion`, the shoulder carries +124.89645 N·m from
gravity, +4.70540 N·m from velocity and +22.73582 N·m from acceleration.
Its total of 152.33767 N·m requires 169.26408 N·m rated output with
10% reserve. The elbow requires 119.15951 N·m rated output. Both exceed
their respective 145 and 110 N·m ratings.

At this speed and pose the same ratings admit signed elbow acceleration
from −43.879300 to +0.158015 rad/s² (rounded). The elbow sets the lower
bound and the shoulder sets the upper. Reversing speed preserves the
quadratic load term for this single moving joint. These are instantaneous
rigid-arm output torques, including an eccentric point payload. Motor
rotor inertia, shaft capability, friction and thermal duty require
separate drive data.

#### Rate the joints across a full speed and acceleration range

In the preceding 20 kg command, replace `--output-speed-rad-s 2` with
`--size-speed-range -2 1 --size-acceleration-range -4 4`. At this fixed
pose each signed joint output has the form `gravity + b × speed² + c × acceleration`.
Its extreme values occur at corners of the rectangle in squared speed and
signed acceleration. The squared-speed interval starts at zero whenever
the requested signed range crosses zero.

In `candidate.output_motion_rectangle`, the shoulder's peak is +152.33767 N·m
at −2 rad/s and +4 rad/s². The wrist roll's largest absolute load occurs
at **zero speed** and +4 rad/s², reaching −12.23966 N·m. With 10% reserve,
shoulder and elbow require ratings of 169.26408 and 119.15951 N·m.
Rerun with `--limits-nm 10 170 120 15 65 15` to pass all six outputs.
The reported corners witness peak absolute demand. Other points can tie
when a coefficient vanishes. The result covers the continuous speed and
acceleration ranges at the specified pose, with only the elbow moving.
Travel through other poses and motor shaft capability require separate checks.

#### Find payload capacity across the motion rectangle

Run the preceding speed and acceleration rectangle with the original output
ratings `--limits-nm 10 145 110 15 65 15`. The 3 mm forearm's
`candidate.output_motion_rectangle.payload_interval` covers **0 through
17.07119727131743 kg** at the specified tool-local center. The upper
witness is the shoulder with elbow speed −2 rad/s and elbow acceleration
+4 rad/s². Replacing `--payload-kg 20` with that mass passes all six
outputs with 10% reserve. The next larger binary64 mass fails.

Each joint's signed output is affine in point mass at each corner of the
squared-speed and acceleration rectangle. Intersecting the two-sided torque
limits at those corners covers the continuous rectangle at this pose.
A balancing payload can produce a positive lower mass bound. An empty
interval means no nonnegative mass meets the stated ratings. Shaft and
structural limits are separate.

#### Use the same payload at several named poses

Save the following as `poses.json` and append `--additional-poses poses.json`
to the preceding rectangle command with the original 145 N·m shoulder rating.
The command's `--pose-rad` supplies the pose named `primary`.

```json
{"extended":[0,0,0,0,0,0],"folded":[0,0.7,-1.4,0,0.7,0]}
```

With 3 mm forearm stock the individual maximum masses are 17.07120 kg
at the primary pose, 15.86899 kg extended and 18.42973 kg folded.
The common interval is **0 through 15.86898804008356 kg**.
At the extended pose the limiting shoulder reaction occurs at zero elbow
speed and +4 rad/s². The 20 kg request fails. The section-specific
`common_pose_payload_interval` retains individual intervals and governing
pose, joint, speed and acceleration. Each named pose covers its continuous
speed and acceleration rectangle. Configurations between poses have not
been evaluated.

#### Size output ratings for 20 kg at every named pose

The preceding command also returns `candidate.common_pose_output_rating_sizing`.
For the 3 mm forearm, each joint rating must accommodate the largest absolute
demand over the three specified configurations and the full speed and
acceleration rectangle at each. The 10% reserve is included.

| Output | Existing N·m | Minimum N·m (rounded) | Governing pose |
| --- | ---: | ---: | --- |
| Shoulder | 145 | 181.717616 | Extended, elbow at 0 rad/s and +4 rad/s² |
| Elbow | 110 | 129.073160 | Extended, +4 rad/s² across the speed range |
| Wrist pitch | 65 | 65.621391 | Folded, elbow at −2 rad/s and +4 rad/s² |

The base yaw, wrist roll and tool roll already meet their output requirements.
Replay with `--limits-nm 10 182 130 15 66 15`. The 20 kg request now passes
at all three poses. The wrist-pitch upgrade comes from the folded pose;
checking the extended pose alone would miss it. The report retains full
precision for threshold replays and lists all governing corner witnesses.

#### Check configurations between the named poses

Append `--interior-samples 3` to the three-pose example using rounded
ratings `--limits-nm 10 182 130 15 66 15`. The command evaluates nine
configurations in file order, inserting quarter, half and three-quarter
joint-angle interpolants between each successive pair. The smallest
interior capacity is **20.06108 kg**, three quarters from primary to
extended. The extended endpoint still governs at **20.03177 kg**. All
nine configurations meet the 20 kg target.

For a case that the endpoint-only screen misses, use primary pose
`0 .6 -1.2 0 .6 0`, a pose file containing
`{"opposite":[0,-0.6,1.2,0,-0.6,0]}`, and ratings `10 177 130 15 80 15`
with the same payload center and motion ranges. Endpoints alone admit
21.58036 kg. With `--interior-samples 1`, the shoulder at
`segment-1@1/2` limits capacity to **19.46923 kg**. The output records
the segment endpoints, interpolation fraction and actual joint angles.
The limit of 256 total poses includes endpoints. Each sampled pose receives
the full single-joint speed and acceleration screen. This calculation
neither bounds unsampled configurations nor models multi-axis travel
between configurations.

#### Compare gravity stress and bending on the same stock and configurations

Append `--gravity-structure` to the nine-configuration 20 kg run with
`--interior-samples 3 --limits-nm 10 182 130 15 66 15`. The static
beam solver receives each design's actual tube dimensions, the eccentric
point payload and the same interpolated joint angles as the output torque
calculation. It includes link self-weight.

| Peak static response | Baseline forearm, 4 mm | Candidate forearm, 3 mm | Governing pose |
| --- | ---: | ---: | --- |
| Forearm root normal stress magnitude, axial plus bending | 5.80829 MPa | 7.37921 MPa | Primary |
| Forearm tip transverse deflection | 28.193 µm | 35.831 µm | Extended |
| Tool-origin displacement from bending of both tubes | 279.167 µm | 307.414 µm | Extended |

Both sets of readings appear under `static_gravity_structure` for their
respective design. The 3 mm arm meets the sampled dynamic output ratings,
while its static bending increases. The beam calculation assumes rigid
joints and small deflections. Acceleration-induced stresses, allowable
stress and permissible tool displacement require separate evaluation.

#### Apply a stress and positioning requirement to the 20 kg arm

Append `--forearm-stress-limit-pa 7000000 --tool-bending-limit-m .0003`
to the nine-configuration 20 kg example. Either option enables the gravity
calculation and can be used independently. Here 7 MPa and 300 µm are
illustrative project requirements. The 4 mm baseline has 1.192 MPa of
stress headroom and 20.833 µm of displacement headroom. The 3 mm option
exceeds the stress ceiling by 0.379 MPa at the primary pose and the
displacement ceiling by 7.414 µm at the extended pose. With those
requirements, only the baseline passes both gravity checks.

For a positioning-only decision, rerun with `--tool-bending-limit-m .00031`
and omit the stress limit. The 3 mm stock then has 2.586 µm of displacement
headroom. An omitted requirement receives no verdict. The per-design
`static_gravity_structure.limit_checks` covers link self-weight and
the specified payload weight. The joint output screen separately includes
velocity and acceleration loads. Its torque reserve applies to output
ratings. Set structural thresholds using the project's material and
positioning requirements.

#### Select a forearm gauge under both sets of requirements

Add `--forearm-walls-m .002 .003 .0035 .004` to the nine-configuration
20 kg example with the 7 MPa stress ceiling, 300 µm tool displacement
ceiling and output ratings `10 182 130 15 66 15`. All alternatives retain
the same 70 × 50 mm outer dimensions and the same sections on other links.

| Wall | Forearm mass | Peak gravity stress | Peak tool bending | Result |
| --- | ---: | ---: | ---: | --- |
| 2 mm | 0.2050 kg | 10.549 MPa | 364.64 µm | Both gravity limits exceeded |
| 3 mm | 0.3022 kg | 7.379 MPa | 307.41 µm | Both gravity limits exceeded |
| 3.5 mm | 0.3494 kg | 6.480 MPa | 291.22 µm | Selected |
| 4 mm | 0.3958 kg | 5.808 MPa | 279.17 µm | Shoulder output rating exceeded at the extended pose |

The selection minimizes forearm mass among the supplied gauges passing
the full output motion rectangle at every sampled pose and all supplied
static gravity limits. The thicker tube improves static bending while its
additional mass raises the required shoulder torque. With only 3 mm and
4 mm in the catalog, `forearm_gauge_selection.selected` is null. Each
option retains failed output joints and governing corners, plus stress
and displacement headroom with their respective pose witnesses. The load
model and pose sampling assumptions are the same as in the preceding
checks. Actual stock availability and other structural requirements enter
through separate checks.

#### Evaluate specified forearm wall deviations

For the preceding gauge comparison, append
`--forearm-wall-deviation-m .0035 -.0002 .0002 --forearm-wall-deviation-m .004 -.0002 .0002`.
Each triple gives the nominal gauge and signed minimum and maximum offsets
in metres. Gauges without offsets retain their nominal-only checks.
The solver rebuilds each actual section, recomputes its mass and repeats
the same joint output and static gravity checks at all nine configurations.
Selection minimizes nominal forearm mass among options whose nominal
geometry and both specified endpoints pass.

The 3.5 mm gauge passes at the illustrative endpoints **3.3 and 3.7 mm**. At
3.3 mm the forearm weighs 0.33065 kg, root stress is 6.80617 MPa and
tool bending is 297.09547 µm, leaving 2.90453 µm of displacement headroom.
At 3.7 mm it weighs 0.36811 kg and tool bending falls to 285.99624 µm.
The 4 mm gauge passes at 3.8 mm but exceeds the shoulder output rating
at 4.2 mm. Widening only the 3.5 mm gauge's minimum offset to −0.0003 m
eliminates the last eligible option. At 3.2 mm the 300 µm bending limit
is exceeded by 0.31532 µm in the extended pose, while stress still passes.
The result evaluates these discrete thicknesses. It does not establish
a bound for every intermediate thickness or account for local wall variation
along a tube.

#### Export the qualifying nominal arm

Append `--export-selected output/qualified-20kg-arm` to the 20 kg gauge
command, using a new directory. The exporter writes nominal upper-arm
and forearm STEP solids, the arm URDF, and a manifest containing the
selected sections, check results, mass, payload center, joint ratings and
sampled poses. The 3.5 mm nominal section is exported; the optional 3.3
and 3.7 mm endpoint checks remain in the qualification record. An empty
eligible set produces no bundle.

```sh
python -m projects.manipulator.wall_export output/qualified-20kg-arm
```

The audit independently reopens both STEP solids and checks mass, centroid
and inertia against the URDF and hollow-stock dimensions. In the
70 × 50 × 3.5 mm example the selected forearm mass is 0.349449805385 kg;
STEP integration returns the same mass to twelve decimal places. Use STEP
for hollow stock geometry. The URDF uses envelope boxes for visualization
and collision and the hollow-link properties for dynamics.

#### Verify the exported URDF tool frame

The selected-gauge export checks its URDF at every pose used for torque
and structural qualification before publishing. Running the preceding
`wall_export` audit repeats the check from the files on disk. It reads
the parent and child links, origin XYZ and roll/pitch/yaw, revolute axis
and fixed tool transform from the URDF. It calculates tool position and
orientation and compares them with the nominal design's forward kinematics.
A position error above 1 nm or an orientation error above 10⁻⁹ rad rejects
the bundle. These numerical tolerances govern file consistency.

In the nine-pose 3.5 mm example, the largest position difference was
1.24 × 10⁻¹⁶ m at the first quarter of the primary-to-extended segment.
The largest orientation difference was 2.65 × 10⁻¹⁶ rad at the folded
pose. The `tool_kinematics` record includes both maxima and their pose
names. This comparison concerns the rigid tool frame at the specified
angles. Physical calibration and elastic deflection are separate measurements.

#### Verify exported travel limits

The same selected-stock audit checks both travel endpoints on each named
revolute joint against the arm model. In the 3.5 mm example all six have
a design range of −3.14 to +3.14 rad. Changing only the exported elbow
lower limit to −3.13 rad causes the audit to fail even if every sampled
pose remains inside the edited range. `tool_kinematics.joint_travel_rad`
lists the verified endpoints for each joint. The endpoints describe design travel. Hardware stops require measurement.

URDF requires effort and velocity fields on each revolute joint. This
export writes 10⁹ in each as an explicit unmodelled placeholder. The
audit identifies their role and verifies both fields. The 182 N·m
shoulder output rating and the −2 to +1 rad/s elbow motion range used
in this example are recorded separately in `motion_gauge_qualification`.
Use that qualification record when interpreting the 20 kg design check.

#### Check bending displacement at the working point

A 100 mm probe measures position away from the tool origin. Add
`--tcp-bending-limit .1 0 0 .00037` to the nine-configuration 20 kg
gauge example. The first three coordinates locate the working point in
the rigid tool frame. The fourth gives its allowable displacement in
metres. The payload center stays at the separately specified
`--payload-com-m .08 .04 .02`. The probe adds no mass in this calculation.

For the 3.5 mm forearm the tool origin bends 291.22 µm at full extension.
At the working point the displacement reaches **360.94 µm**, leaving
9.06 µm against a 370 µm allowance. A 350 µm allowance rejects this
gauge even though it passes the original 300 µm origin requirement.
The projection adds the beam's three-component origin displacement to
the cross product of the small tool rotation with the tool-local offset.
The report retains both signed vectors at the governing pose. These are
static gravity and beam-bending contributions with rigid joints. Probe
flexibility, tube torsion and inertial deflection require separate models.

#### Size the rigid probe length

Append `--probe-length-limit 1 0 0 .00037` to the nine-pose 20 kg
example. The first three numbers specify a direction in tool coordinates.
The last is the allowable displacement magnitude in metres. For each
pose the solver intersects the line of predicted probe-tip displacements
with the tolerance sphere, then intersects the resulting nonnegative
length intervals over all sampled poses.

With 3.5 mm nominal forearm stock the allowable probe length along +X
is **0 to 112.993 mm** (rounded). The extended pose sets the upper end.
The same positioning requirement gives **83.847 mm** with 3 mm stock.
A 100 mm probe therefore meets this displacement requirement on the
3.5 mm forearm. Replaying 112.99 and 113.00 mm with
`--tcp-bending-limit .11299 0 0 .00037` and
`--tcp-bending-limit .11300 0 0 .00037` gives pass and fail, respectively.

The inverse result is diagnostic. Use the fixed working-point check
to qualify a chosen length during gauge selection. Each nominal gauge
and each specified wall endpoint has its own inverse result. The model
holds the payload mass and center fixed as the massless rigid probe length
changes. It includes static bending of the two tubes under gravity.
Probe flexibility and added probe weight require further input.

#### Choose one probe length for the specified wall endpoints

In the preceding 20 kg, 370 µm example, add
`--forearm-wall-deviation-m .0035 -.0001 .0001`. The 3.5 mm nominal
stock permits 112.993 mm at full extension. The 3.4 and 3.6 mm endpoint
models admit 107.570 and 118.232 mm, respectively. Their intersection with
the nominal result gives **0 through 107.569848 mm**. The thin endpoint at
the extended pose governs. A 107.56 mm working point passes all three.
At 107.58 mm the thin endpoint fails while the nominal wall passes.

Each gauge reports `common_probe_length_interval`. An unbounded feasible
interval has a null upper limit. If finite lower and upper limits conflict,
the record identifies both bounds and their stock and pose witnesses.
An individually infeasible endpoint is recorded separately. The calculation
covers the nominal gauge and the specified wall endpoints at the sampled
poses. Intermediate wall thicknesses require separate evaluation.

#### Include the probe's own weight in the static check

For a 20 kg workpiece and a separate 0.5 kg rigid tool, use the static
payload command. Specify the centers of mass and the working point
independently in tool-local axes. Save this object as `static-poses.json`:

```json
{"primary":[0,0.5,-1,0.2,0.5,0.3],"extended":[0,0,0,0,0,0],"folded":[0,0.7,-1.4,0,0.7,0]}
```

```sh
python -m projects.manipulator.payload --target-kg 20 --payload-com-m .08 .04 .02 \
  --tool-mass-kg .5 --tool-com-m .05 0 0 --tcp-bending-limit .1 0 0 .00037 \
  --compare-section forearm .07 .05 .0034 --forearm-stress-limit-pa 7000000 \
  --waypoints static-poses.json --interior-samples 3 --margin 1 \
  --limits-nm 10 182 130 15 66 15
```

With the 3.4 mm wall, changing only `--tool-mass-kg` from zero to 0.5
raises the maximum displacement at the 100 mm working point from
364.657 to **373.079 µm**, exceeding the 370 µm allowance by 3.079 µm
at full extension. Forearm root normal stress at the primary pose rises
from 6.638 to **6.785 MPa**, within the illustrative 7 MPa limit.
The gravity solver includes link self-weight and the separate first
moments of the tool and workpiece. The probe itself is rigid. This
static calculation supplies no drive acceleration or tool inertia rating.

#### Size a tool mass budget for the working point

Append `--size-tool-mass` to the static command above. Keep the workpiece
at 20 kg, the tool center at +50 mm, the working point at +100 mm and the
allowable bending displacement at 370 µm. The tool mass is the only
variable. The solver retains link self-weight and workpiece load and adds
the signed displacement response to one kilogram at the tool center.
Intersecting the resulting displacement lines with the tolerance sphere
gives the tool mass interval over the nine poses.

| Forearm stock | Maximum tool mass | Governing pose |
| --- | ---: | --- |
| 70 × 50 × 3.4 mm | 0.317195 kg | Extended |
| 70 × 50 × 3.5 mm | 0.543287 kg | Extended |

For the second row change `--compare-section forearm .07 .05 .0034` to
`--compare-section forearm .07 .05 .0035`. Both intervals begin at
zero. A 0.5 kg tool passes the 3.5 mm TCP criterion and exceeds the
3.4 mm limit. The result `tcp_tool_mass_interval` applies only to
static gravity bending at the specified working point. Torque ratings,
stress allowables, probe compliance and moving loads are separate.

#### Size tool mass against both TCP bending and forearm stress

With `--size-tool-mass` and `--forearm-stress-limit-pa`, the static
command also returns `tcp_and_forearm_tool_mass_interval`. It intersects
the TCP interval with the signed gravity stress constraints at all four
forearm root corners at every sampled pose. Each corner retains its own
zero-tool stress and signed change per kilogram at the fixed tool center.

For the 3.4 mm forearm, 20 kg workpiece and 100 mm working point above,
a 7 MPa limit leaves TCP displacement governing at **0.317195 kg** in
the extended pose. Change only the stress limit to `6700000`. The allowable
tool mass falls to **0.210481 kg** at the primary pose, where the
`+y,+z` corner is in tension. Its initial stress is 6.637959 MPa and
its slope is +0.294760 MPa/kg. The TCP-only result is still available
separately. The combined interval covers these two static criteria.
Other links, drive ratings and dynamic stress require separate checks.

#### Include joint holding ratings in the tool mass budget

The static tool mass command also returns `structural_and_holding_tool_mass_interval`.
It retains the 20 kg workpiece as a fixed gravity load and varies the
tool mass at its own center. At each sampled pose the signed holding
torque is affine in that mass. The solver intersects the symmetric output
ratings, using `margin × |holding torque| ≤ rating`, with the TCP interval
and the forearm root stress interval when a stress limit is supplied.

For the 3.4 mm, 370 µm and 7 MPa example, replace the shoulder rating and
torque multiplier with `--limits-nm 10 152 130 15 66 15 --margin 1.1`.
The tool mass ceiling drops from **0.317195 kg** for structural checks
alone to **0.222093 kg**. Shoulder holding torque at the extended pose
governs. At the upper bound its physical magnitude is 138.18182 N·m,
which uses the full 152 N·m rating after the multiplier. Reducing the
multiplier to 1.0 restores the TCP limit. Tightening the stress
ceiling to 6.7 MPa with the 1.1 multiplier makes forearm stress govern
at 0.210481 kg. The torque multiplier applies to the actuator check only.

#### Size the holding outputs for a chosen tool

For the preceding 3.4 mm wall and 152 N·m shoulder case, specify
`--tool-mass-kg .5` and retain the 20 kg workpiece and 1.1 torque
multiplier. Each `joint_requirements` row identifies the pose of peak
absolute demand. `signed_holding_nm` is the physical output torque at
that pose. `required_nm` is its magnitude times the configured multiplier.
The row also reports the supplied rating, signed spare and additional
rating required. The first pose attaining a tied maximum is retained.

| Joint | Governing pose | Signed holding torque (N·m) | Minimum rating (N·m) |
| --- | --- | ---: | ---: |
| Base yaw | Primary | 0.000 | 0.000 |
| Shoulder | Extended | +139.953 | 153.949 |
| Elbow | Extended | +99.186 | 109.104 |
| Wrist roll | Primary | −10.241 | 11.265 |
| Wrist pitch | Three quarters from extended to folded | +48.505 | 53.355 |
| Tool roll | Primary | −7.077 | 7.785 |

Only the shoulder requires an upgrade, by 1.949 N·m. Rerun with
`--limits-nm 10 154 130 15 66 15`. All six holding ratings pass for
the 0.5 kg tool. The static TCP displacement remains 373.079 µm,
above its 370 µm allowance. Output torque adequacy and beam stiffness
answer different design questions.

#### Resolve the 20 kg tool-point displacement miss by choosing a wall

On the preceding 0.5 kg tool run, retain the 154 N·m shoulder, 1.1 torque
multiplier, 7 MPa root normal stress limit and 370 µm TCP allowance.
Supply `--forearm-walls-m .0034 .0035 .0036` to the static payload
command. It evaluates actual candidate thicknesses with the same outer
dimensions, two distinct centers of mass, and nine poses.

| Forearm wall | Forearm mass | Peak TCP bending | Peak root stress | Governing decision |
| --- | ---: | ---: | ---: | --- |
| 3.4 mm | 340.066 g | 373.079 µm | 6.785 MPa | Exceeds TCP allowance |
| 3.5 mm | 349.450 g | 369.278 µm | 6.623 MPa | Passes all three checks |
| 3.6 mm | 358.798 g | 365.693 µm | 6.471 MPa | Shoulder requires 154.00434 N·m |

`static_forearm_gauge_selection.selected` is the lightest passing entry:
3.5 mm adds **9.383 g** relative to the 3.4 mm catalog entry and leaves
**0.722 µm** of predicted TCP headroom. The 3.6 mm option improves
positioning but consumes the last shoulder torque margin. If only 3.4
and 3.6 mm are available, `selected` is null. This discrete nominal
calculation concerns static gravity. Manufacturing deviations, elastic
model error and moving loads require their own assessments.

#### Check the loaded tool at specified stock endpoints

Retain the actual 20 kg workpiece, 0.5 kg tool, 154 N·m shoulder rating,
1.1 torque multiplier, 7 MPa stress limit and 370 µm TCP limit above.
Append `--forearm-wall-deviation-m .0035 -.0001 .0001` to the static
gauge command. Each endpoint rebuilds the link section and its self-weight.
The 3.5 mm nominal gauge passes, but its 3.4 mm endpoint exceeds the TCP
allowance by 3.079 µm and its 3.6 mm endpoint exceeds the shoulder rating
by 0.00434 N·m. The full catalog has no qualifying option.

Replace the offsets with `--forearm-wall-deviation-m .0035 -.00001 .00001`.
The 3.49 mm and 3.51 mm endpoints both pass. The thin endpoint gives
369.648 µm of TCP displacement and 6.639 MPa of forearm root stress.
The thick endpoint gives 368.910 µm and 6.608 MPa. The smallest checked
TCP headroom is **0.352 µm**. These illustrative offsets qualify only the
nominal wall and the two specified thicknesses in the static model.
They do not establish a continuous thickness bound or validate physical
manufacturing tolerances.

#### Compare tube profiles at the same wall tolerance

On the loaded static gauge command, use `--forearm-walls-m .0035`,
`--forearm-wall-deviation-m .0035 -.0001 .0001` and
`--forearm-profile-m .070 .050 --forearm-profile-m .075 .044 --forearm-profile-m .080 .038`.
Each pair is outer height then width, in metres, in the existing forearm
link frame. The 20 kg workpiece, 0.5 kg tool, nine configurations, holding
ratings, and stress and positioning limits remain the same for each stock.

| Outer height × width | Nominal forearm mass | TCP at 3.4 mm | Root stress at 3.4 mm | Nominal and both endpoints |
| --- | ---: | ---: | ---: | --- |
| 70 × 50 mm | 349.450 g | 373.079 µm | 6.785 MPa | Thin wall exceeds TCP limit; thick wall exceeds shoulder rating |
| 75 × 44 mm | 346.357 g | 360.812 µm | 6.775 MPa | Pass |
| 80 × 38 mm | 343.265 g | 351.444 µm | 6.847 MPa | Pass, lightest candidate |

The 80 × 38 mm section removes **6.185 g** from the nominal 70 × 50 mm
reference. Its thinner endpoint leaves 18.556 µm of working-point
displacement headroom and 0.153 MPa of root stress headroom. At the thicker
endpoint the corresponding values are 345.036 µm and 6.529 MPa of demand.
This comparison covers the specified static criteria. The changed outer
dimensions need a separate fit and clearance check before use, and the
three wall thicknesses do not bound every intermediate thickness.

#### Compare sampled stock clearance for the selected outer profile

Append `--check-selected-clearance` to the preceding profile catalog
command. With the optional CAD kernel installed, it places each link's
hollow solid at the nine analysis configurations and measures distances
on the reimported STEP solids. It compares the selected 80 × 38 mm stock
with the reference 70 × 50 mm outer profile at the same 3.5 mm nominal
wall. The clearance report is independent of the static eligibility tests.

Six link solids give 15 possible pairs. Five parent–child pairs are
excluded as intentional mating regions. Across the ten remaining
pairs at nine poses, neither profile showed contact or overlap. At the
folded pose the closest gap for both arms was **64.395 mm**, between the
wrist roll body and tool flange. The closest forearm gap, also folded,
was **66.005 mm** to the wrist pitch body for both profiles. Full extension
changed the nearest neighbor. The reference forearm lay **80.500 mm**
from the wrist pitch body. The selected forearm lay **77.957 mm** from
the base column. World-space witness points identify the measured surfaces.

This covers rigid nominal stock at the sampled poses. Joint internals,
fasteners, cables, the probe, workpiece geometry and surrounding fixtures
are absent. The workpiece and tool masses in the load model do not create
collision solids. Adjacent mating clearances, elastic displacements and
paths between samples require separate checks.

#### Require clearance during profile selection

Use `--min-forearm-gap-m` to require physical separation and a minimum
distance between the forearm stock and every nonadjacent stock solid.
All sampled poses and all specified stock thicknesses must pass along
with the gravity checks. Contact within the CAD contact tolerance
or a measured overlap rejects a case even at a zero gap requirement.
The report identifies the closest pair, pose, measured gap and headroom.
It omits CAD evaluation for thicknesses already failing the static checks.

For a **single extended configuration**, save
`{"extended":[0,0,0,0,0,0]}` in a waypoint file. Use the preceding
three-profile catalog with nominal `--forearm-walls-m .0035`, omit wall
deviations, choose that waypoint file and set `--interior-samples 0`.
Retain the same loads, ratings, structural tolerances and margin. At a
79 mm forearm clearance requirement (`--min-forearm-gap-m .079`), the
80 × 38, 75 × 44 and 70 × 50 profiles measure 77.957, 80.053 and
80.500 mm respectively. All three pass the static checks at this pose.
The 75 × 44 mm option is the lightest satisfying the gap. Raising the
requirement to 81 mm leaves no selection. This is a pose-specific fit
decision. In the original nine-pose study the folded forearm gap is
66.005 mm for both the original reference and 80 × 38 mm profiles.

#### Reserve extra clearance at a named configuration

Return to the **nine-configuration** loaded profile comparison (three
interior samples per segment and the 3.5 mm nominal wall with ±0.1 mm
endpoints). Add `--min-forearm-gap-m .065 --pose-forearm-gap extended .079`.
All nine poses receive the same structural checks. The clearance requirement
is 79 mm at full extension and 65 mm at the other eight poses. A pose entry
cannot relax a larger global requirement. Without a global requirement,
only the named poses receive clearance acceptance criteria.

The 75 × 44 mm section is the lightest eligible option (346.357 g nominal).
At extension it has 80.053 mm of clearance, or 1.053 mm of headroom.
At the folded pose the forearm and wrist pitch body are 66.005 mm apart.
This gives the smallest margin, **1.005 mm** above the 65 mm requirement. Both specified wall
endpoints also pass. The 80 × 38 mm option fails at full extension, where
77.957 mm leaves a 1.043 mm shortfall. The 70 × 50 mm nominal section
passes clearance but its specified wall endpoints fail structural or holding
requirements. Each clearance result records the applicable requirement,
gap and margin per assessed pose. CAD contact or overlap at any assessed
pose fails independently of the requested distance.

#### Publish the selected static profile

On the nine-pose, 65 mm global and 79 mm extended clearance command above,
add `--export-selected output/static-75x44`. The destination must be new.
The resulting nominal forearm STEP is **75 × 44 × 3.5 mm**. The full arm
URDF uses that same section. Its forearm mass is **0.346357329231 kg**.
The upper-arm STEP and the nominal sections of all links accompany it.

```sh
python -m projects.manipulator.wall_export output/static-75x44
```

The audit reopens STEP and URDF to compare mass, center and inertia and
checks tool kinematics at the nine recorded configurations. The manifest's
`static_gauge_qualification` records the separate 20 kg workpiece and
0.5 kg tool centers, all six holding demands and ratings, structural
limits and results, and each pose's applicable clearance requirement
and witness at nominal and specified endpoint walls. The CAD represents
nominal stock. The two thickness endpoints are evaluated design cases. A failed selection produces no bundle. Publication
preserves an existing destination and uses the existing atomic exporter.

#### Reanalyse a saved static qualification

```sh
python -m projects.manipulator.wall_export artifacts/design/static-75x44-001 --replay-static
```

The default audit reopens the STEP and URDF files. With `--replay-static`,
the command also rebuilds the nominal arm from the manifest's section
dimensions and reruns the static payload solver at the stored joint angles
with the recorded workpiece, tool, TCP, ratings and torque multiplier.
It compares peak bending displacement, signed displacement components,
forearm root stress and six signed holding demands with their recorded
poses, rating requirements and headroom. A discrepancy fails the command.

For the 75 × 44 × 3.5 mm bundle, the nine-pose replay gives **357.293 µm**
at the TCP in the extended pose and **6.613122 MPa** at the forearm root
in the primary pose. The extended shoulder demand is +139.97030 N·m,
requiring 153.96733 N·m after the 1.1 multiplier. The software replay
covers nominal stock. Endpoint and collision checks use their own
procedures. CAD readback checks the exported geometry. Physical stress,
deflection and holding measurements require a built arm and instrumentation.

#### Reanalyse the specified static wall endpoints

```sh
python -m projects.manipulator.wall_export artifacts/design/static-75x44-001 --replay-static-endpoints
```

The endpoint option runs the nominal check and reconstructs each actual
wall from the nominal section and its signed offset. It checks the stored
endpoint label, dimensions, mass, common TCP and stress requirements,
then repeats the same nine-pose structural and holding analysis.

| Actual wall | Peak TCP displacement | Peak forearm root stress | Shoulder rating headroom |
| --- | ---: | ---: | ---: |
| 3.4 mm | 360.812 µm | 6.774974 MPa | 0.060322 N·m |
| 3.6 mm | 353.975 µm | 6.460423 MPa | 0.005125 N·m |

The thin endpoint governs the TCP and stress margins. The thick endpoint
governs the shoulder margin. TCP and shoulder are governed
by full extension and stress by the primary pose. Read the `endpoints`
entries under `nominal_static_replay` for all six joints and witnesses.
A static selection with no specified offsets returns an empty endpoint
mapping. This replay checks recorded engineering calculations at discrete
walls. It does not rerun CAD clearance or measure manufactured hardware.

#### Place the tool center of mass under a holding torque ceiling

Run the preceding static load command with the selected profile's thick
endpoint `--compare-section forearm .075 .044 .0036` and add
`--size-tool-com-x`. Use the nine study poses, 154 N·m shoulder,
1.1 torque multiplier, 20 kg workpiece at (0.08, 0.04, 0.02) m and
0.5 kg tool with `--tool-com-m .05 0 0`. The solver varies only the
signed tool-local X coordinate of its center of mass. The workpiece
and all joint configurations remain fixed.

At the nominal +50 mm coordinate the shoulder has 0.005125 N·m of
rating headroom. The upper holding-only coordinate is **+50.950116 mm**
with the arm extended. Moving the tool center outward by
**0.950116 mm** exhausts the available torque margin. A forward run
at +50.94 mm passes, and +50.96 mm fails. The mathematical lower
bound is −22.07884 m, set by wrist pitch; the holding model supplies no
physical packaging boundary. The interval comes from signed torque
responses to shifting the gravity line of action. Stress, TCP bending,
clearance and dynamic inertia need their own checks for an altered tool.

#### Combine tool balance and structural limits

For the 75 × 44 × 3.6 mm example above, add
`--tcp-bending-limit .1 0 0 .00037 --forearm-stress-limit-pa 7000000`
to the `--size-tool-com-x` run. The report field
`structural_and_holding_tool_com_x_interval` intersects the holding
interval with the supplied structural limits across the nine poses.
Only mass distribution changes. The 100 mm working point, tool mass,
workpiece and external geometry stay fixed.

| TCP allowance | Forearm stress limit | Maximum tool center X | Active limit |
| ---: | ---: | ---: | --- |
| 370 µm | 7 MPa | 50.950116 mm | Extended shoulder |
| 353.98 µm | 7 MPa | 50.317930 mm | Extended TCP displacement |
| 370 µm | 6.4605 MPa | 50.233530 mm | Primary pose, +Y,+Z root corner |

The last two rows use illustrative thresholds to isolate the limiting
condition. Under gravity the signed corner stresses and displacement
vectors vary linearly with the change in X. Each pose constrains the
displacement magnitude and each forearm corner constrains signed normal
stress. The resulting interval describes static loads. Packaging,
tool compliance and acceleration require separate checks.

#### Apply tool placement limits to the static stock catalog

Add `--size-tool-com-x` to the 75 × 44 mm profile study with the 3.5 mm
nominal wall, signed ±0.1 mm endpoints, 1.1 holding multiplier and 154 N·m
shoulder. With the 370 µm TCP and 7 MPa stress limits, the upper tool-local
X center coordinates are 61.184 mm for the 3.4 mm endpoint, 56.057 mm
nominally and **50.950 mm** for 3.6 mm. Thus the catalog's common upper
limit gives 0.950 mm outward allowance from the 50 mm reference. The
thick endpoint and extended shoulder govern.

Read `common_tool_com_x_interval` on each catalog option. The recorded
bounds concern static loading at the three specified thicknesses. The
100 mm working point and external shape stay fixed as mass redistributes
within the tool. At +52 mm the nominal wall passes, but the thick endpoint
fails. The selector evaluates the entered center and any required CAD
clearance independently of the available adjustment range.

#### Require a tool center placement tolerance

For the preceding 75 × 44 mm candidate, add `--tool-com-x-tolerance-m .001`
to require ±1 mm about the X coordinate given by `--tool-com-m`. This option
computes the common interval automatically and gates selection before CAD
export. With a +50 mm center, the requested range is +49 to +51 mm.
The fixed-center design passes, but the +51 mm end exceeds the common
upper bound by **0.049884 mm**. The recorded upper witness is the extended
shoulder on the 3.6 mm wall. Restricting the catalog to this profile
therefore produces no selection and no exported bundle.

Move the specified center to +49.9 mm (`--tool-com-m .0499 0 0`) and
retain the same 1 mm half-width. The required +48.9 to +50.9 mm interval
passes, with 0.050116 mm remaining at its upper end. These coordinates
describe tool mass redistribution at fixed workpiece and TCP locations.
Nominal and the two specified wall thicknesses are checked at the nine
poses. The tool X requirement covers every coordinate between its endpoints
under the affine static gravity model.

#### Size a holding output to retain the original center tolerance

With the preceding `--tool-com-x-tolerance-m .001` at a +50 mm tool
center, inspect `tool_com_x_tolerance.holding_ratings` on each catalog
option. For each joint the report takes the largest absolute holding
demand over every pose, the requested X endpoints and the specified
stock cases, including nominal. At fixed stock and pose the signed
demand varies linearly with X, so these endpoints cover the full X range.
The signed witness, required output rating including the multiplier,
specified rating, spare and deficit accompany the governing stock, X and pose.

For the 75 × 44 mm gauge only the shoulder has a deficit. At the 3.6 mm
wall, +51 mm tool center and extended pose, the computed holding torque is
+140.000245 N·m. The 1.1 multiplier requires **154.000269 N·m**, against
154 N·m specified. Replaying the unrounded mass/pose model with
`--limits-nm 10 154.001 130 15 66 15` admits +50 ±1 mm. This small
difference is a model threshold. Hardware selection requires margin for
load, material and assembly uncertainty.

#### Find the workpiece mass ceiling across the tool placement tolerance

The same catalog report includes `tool_com_x_tolerance.workpiece_holding_interval`.
It holds the 0.5 kg tool fixed in mass, keeps the workpiece center at
(0.08, 0.04, 0.02) m and varies workpiece mass. It intersects the static
holding envelopes for every sampled pose, nominal and specified endpoint
walls, and both extremes of the +50 ±1 mm tool center. Signed joint torque
is affine in the center coordinate, so the endpoint checks cover that
continuous placement range.

For 75 × 44 mm stock and the 1.1 multiplier, a 154 N·m shoulder permits
**0 to 19.9999633 kg**. At 155 N·m, that interval becomes **0 to
20.1362890 kg**. Both upper limits come from the extended shoulder at
the 3.6 mm wall and +51 mm tool center. These values are calculated
holding limits. The few tens of milligrams separating the first result
from 20 kg are below any demonstrated physical accuracy. The workpiece
mass interval is diagnostic. TCP displacement, stress and clearance
are evaluated separately for the requested workpiece during selection.

For a forward check at 155 N·m, set `--target-kg 20.1` and then
`--target-kg 20.14`. At +51 mm on the thick wall the required shoulder
ratings are 154.734 and 155.027 N·m respectively. The lighter workpiece
also meets the specified bending and root stress checks across the three
wall cases at both tool center endpoints.

#### Include TCP and stress in workpiece capacity across the tool tolerance

Read `workpiece_static_interval` next to the holding-only interval. For
each specified stock and tool placement endpoint, it combines the
no-workpiece gravity response (links plus tool) with the signed response
to a unit workpiece at the specified center. It intersects the working
point displacement sphere, all four forearm root corner stress limits
and all six holding ratings. At each fixed workpiece mass the stresses
and torques are affine in tool X and the displacement norm is convex.
The two X endpoints therefore cover intermediate tool placements.

With the 75 × 44 mm catalog example, 155 N·m at the shoulder gives the
same **20.136289 kg** upper bound in both reports. The extended shoulder
governs at 3.6 mm and +51 mm. At 170 N·m the holding-only bound reaches
22.181174 kg, but the combined maximum is **20.528906 kg**. The TCP at
full extension reaches 370 µm on the 3.4 mm wall with tool X at +51 mm.
Additional shoulder capacity cannot improve this structural limit. This
interval covers the stated static criteria, discrete wall cases and
sampled poses. Clearance acceptance is reported separately.

At 160 N·m the combined ceiling is already 20.528906 kg. Forward
checks at 20.528 and 20.529 kg give 369.984 and 370.002 µm at the
limiting configuration. The additional 10 N·m of shoulder rating
therefore yields no further mass capacity in this model.

#### Require the complete workpiece production range

For the 75 × 44 mm option use a 160 N·m shoulder
(`--limits-nm 10 160 130 15 66 15`), a 20 kg target, a 0.5 kg tool at
+50 ±1 mm, and the previously specified 3.4, 3.5 and 3.6 mm walls.
Add `--workpiece-mass-tolerance-kg .5` to require all workpiece masses
from 19.5 through 20.5 kg. The combined ceiling is
20.5289057 kg, giving 0.0289057 kg of spare capacity at the requested
upper end. Changing the half-width to 0.6 kg requests 19.4 through
20.6 kg. That option fails by **0.0710943 kg** and cannot be exported.
The 3.4 mm wall at a +51 mm tool center governs through the 370 µm
TCP displacement limit at full extension.

If no tool center tolerance is supplied, the same command evaluates
the fixed tool center. Mass ranges must remain nonnegative. The
`workpiece_mass_tolerance` record gives lower and upper shortfalls against
the combined holding, TCP and stress interval. Other configured selection
criteria still apply.

#### Locate the structural shortfall over the requested mass range

Use `workpiece_mass_tolerance.worst_structure` on the preceding 20 ±0.6 kg
run. It reports separate governing configurations for the TCP displacement
magnitude and the maximum absolute signed forearm root corner stress.
For the 75 × 44 mm section both occur at the 3.4 mm wall, +51 mm tool
center and 20.6 kg workpiece, but at different poses:

| Metric | Peak | Headroom | Witness |
| --- | ---: | ---: | --- |
| Working-point displacement | 371.232759 µm | −1.232759 µm | Extended |
| Forearm root normal stress | +6.971452 MPa | +0.028548 MPa | Primary, +y,+z corner in tension |

At each pose and stock the static displacement vector and signed corner
stresses are affine in workpiece mass and tool center X for a fixed tool
mass. Their magnitudes attain a maximum at a rectangle corner. The report
uses the existing zero-workpiece and unit-workpiece beam responses and
checks both mass and X endpoints. A larger output torque rating alone
cannot remove the 1.233 µm TCP excess.

#### Size holding actuators over the workpiece range

Repeat the preceding 20 ±0.6 kg study with
`--forearm-profile-m .076 .043` and a 160 N·m shoulder. Inspect each stock
option's `workpiece_mass_tolerance.holding_ratings`. For each actuator,
the report retains the signed gravity torque at the governing pose, the
margin-adjusted required output rating, and the spare capacity or deficit.
It checks both mass extremes and both tool X extremes for each specified
wall and sampled pose. The absolute holding torque for a fixed wall and
pose reaches its maximum at a corner of this load rectangle.

The 76 × 43 mm profile has the same section area as the 75 × 44 mm
profile at equal wall thickness. Its extended shoulder requires
+144.001358 N·m at 20.6 kg, +51 mm tool X and the 3.6 mm wall.
The 1.1 torque multiplier yields a 158.401494 N·m required rating and
1.598506 N·m spare. The existing `tool_com_x_tolerance.holding_ratings`
gives the nominal 20 kg comparison, 154.000269 N·m required and
5.999731 N·m spare. These figures describe stationary gravity loading.

#### Check the loaded 76 × 43 mm section during elbow startup

At the specified 3.6 mm wall, place the 20.6 kg workpiece at tool-local
(80, 40, 20) mm and the 0.5 kg rigidly attached tool at (51, 0, 0) mm.
Each point contributes gravity and translational inertia at its own
center. At full extension all axes start at rest, the elbow accelerates,
and the other axes hold their angles.

```sh
python -m projects.manipulator.startup_torque --pose-rad 0 0 0 0 0 0 \
  --joint j3_elbow --acceleration-rad-s2 4 --size-acceleration-range -4 4 \
  --payload-kg 20.6 --payload-com-m .08 .04 .02 \
  --tool-mass-kg .5 --tool-com-m .051 0 0 --compare-section forearm .076 .043 .0036 \
  --limits-nm 10 160 130 15 66 15 --rating-reserve .09090909090909091
```

Read `candidate.output_rating_sizing.joints`. A reserve of 1/11 of rated
output corresponds to a 1.1 multiplier on demand.

| Joint | Torque at −4 rad/s² | Torque at +4 rad/s² | Required rating across both | Specified rating |
| --- | ---: | ---: | ---: | ---: |
| Shoulder | +115.718740 N·m | +172.283975 N·m | 189.512373 N·m | 160 N·m |
| Elbow | +81.822692 N·m | +122.314609 N·m | 134.546070 N·m | 130 N·m |

At +4 rad/s² the shoulder carries +144.001358 N·m of gravity torque
and +28.282618 N·m of acceleration torque. Reversing acceleration brings
the required shoulder rating down to 127.290614 N·m. These are rigid-body
joint output demands at one pose. The point loads omit each object's
rotational inertia about its own center. Motor capability and dynamic
structural deflection require separate measurements or models.

#### Find one elbow startup limit for nine sampled poses

Use the same 76 × 43 × 3.6 mm section, point loads, output ratings and
1/11 reserve as above. Create the additional poses file:

```sh
echo '{"extended":[0,0,0,0,0,0],"folded":[0,0.7,-1.4,0,0.7,0]}' > startup-poses.json
```

Replace `--pose-rad 0 0 0 0 0 0` in the preceding command with
`--pose-rad 0 .5 -1 .2 .5 .3 --additional-poses startup-poses.json --interior-samples 3 --size-speed-range 0 0`.
The three named poses and six interpolated configurations are separate
starts from rest. At each configuration the six signed output
requirements are affine functions of elbow acceleration.

`candidate.common_startup_acceleration_interval` gives a shared signed
range of **−40.937640 through +0.205524 rad/s²** (rounded here). Both
ends are governed by the shoulder at full extension. For a symmetric
±4 rad/s² specification, `candidate.common_pose_output_rating_sizing`
requires 189.512373 N·m at the shoulder and 134.546070 N·m at the elbow.
Changing these ratings to 190 and 135 N·m passes all nine starts. The
wrist pitch requires 65.948754 N·m of its 66 N·m rating. Motion between
samples and loads at nonzero speed are outside this startup interval.

#### Determine allowable elbow acceleration while moving

In the nine-pose command above, use `--limits-nm 10 190 135 15 66 15`
and `--size-speed-range -2 1`. Read
`candidate.common_motion_acceleration_interval`. At these nine
configurations, every elbow speed from −2 through +1 rad/s permits
accelerations in the shared range **−43.459442 to +2.990955 rad/s²**
(rounded). The primary pose's wrist roll sets the lower bound, while
wrist pitch in the folded pose sets the upper bound. Both occur at
−2 rad/s. The requested +4 rad/s² therefore exceeds the moving bound
even though it passes at zero speed with these ratings.

For a single moving joint at fixed configuration, each output torque is
affine in signed acceleration and speed squared. The intersection uses
the smallest and largest squared speeds in the supplied range, including
zero when direction can reverse. Its witnesses retain the signed speeds
that realize each squared speed. This result covers the speed range at
each sampled configuration under the specified output ratings and reserve.

For the full ±4 rad/s² range, the same run's output rating sizing gives
68.310193 N·m for wrist pitch (rounded upward to six decimal places).
The other five specified ratings cover the requested rectangle.

With `--limits-nm 10 190 135 15 69 15`, the common upper bound becomes
4.062695 rad/s². The shoulder at full extension and zero speed governs.

#### Set a shared elbow speed limit for a required acceleration range

Read `candidate.common_motion_speed_interval` in the same nine-pose run
with `--size-acceleration-range -4 4 --size-speed-range -2 1`. The
reported speed magnitude interval covers every requested acceleration at
each sampled pose. Since the velocity term depends on speed squared,
either direction is admissible at a qualifying magnitude.

| Wrist pitch rating | Allowable elbow speed magnitude | Governing pose at +4 rad/s² | Requested speeds −2 to +1 rad/s |
| --- | ---: | --- | --- |
| 66 N·m | 0 to 0.479443 rad/s | Extended | Fail |
| 69 N·m | 0 to 2.156861 rad/s | Folded | Pass |

For the second row change only the ratings to
`--limits-nm 10 190 135 15 69 15`. Both rows are governed by wrist
pitch. The torque model includes the two separate point loads and a
1/11 rating reserve. The reported speeds are joint-output torque limits
for the sampled configurations. Motor speed ratings require separate data.

#### Compare elbow motor torque and shaft speed

Add the following options to the nine-pose 69 N·m wrist run (elbow
speeds −2 to +1 rad/s and accelerations ±4 rad/s²):

```sh
--motor-ratios 40 60 --rotor-inertia-kg-m2 .0005 --startup-transmission .9 .8 .85
```

The illustrative efficiencies are 0.90 driving and 0.80 backdriving,
with a separately specified blocked torque factor of 0.85. Read
`candidate.common_motion_motor_sizing.candidates`:

| Reduction | Peak shaft torque | Rotor contribution at peak | Required shaft rating at 1/11 reserve | Peak shaft speed magnitude |
| ---: | ---: | ---: | ---: | ---: |
| 40:1 | 3.477628 N·m | +0.080 N·m | 3.825391 N·m | 80 rad/s |
| 60:1 | 2.385085 N·m | +0.120 N·m | 2.623594 N·m | 120 rad/s |

At full extension and +4 rad/s², the elbow requires +122.314609 N·m.
Driving transfer at 60:1 requires 122.314609/(60 × 0.9) N·m at the
shaft, plus rotor inertia times shaft acceleration. This peak occurs
both at incipient positive motion and at positive speed. Maximum shaft
speed occurs at −2 rad/s elbow speed. The two peaks can occur separately.

For this single moving axis the centripetal force produces zero moment
around its own axis. At each sampled pose its output torque is affine
in acceleration. Within each nonzero speed direction the transmission
torque increases monotonically with signed output torque, including
when power reverses. The calculation checks both acceleration ends,
both speed directions present, and standstill when included. At zero
speed it uses incipient motion in the acceleration direction or the
blocked factor when acceleration is also zero. These figures size shaft
demand. Checking a candidate motor requires its torque–speed curve and
applicable duty rating.

#### Select a reduction using paired shaft torque and speed

Repeat the nine-pose motor study with the previous transfer factors
and rotor inertia. Supply three ratios and an illustrative shaft torque
curve, with speeds in rad/s and torques in N·m:

```sh
--motor-ratios 40 50 60 --shaft-curve-point 0 3.5 --shaft-curve-point 50 3.2 \
  --shaft-curve-point 100 2.4 --shaft-curve-point 120 1.8
```

| Ratio | Governing shaft speed | Required torque including reserve | Available at that speed | Spare |
| ---: | ---: | ---: | ---: | ---: |
| 40:1 | +40 rad/s, motoring | 3.825391 N·m | 3.260000 N·m | −0.565391 N·m |
| 50:1 | +50 rad/s, motoring | 3.099913 N·m | 3.200000 N·m | +0.100087 N·m |
| 60:1 | −120 rad/s, backdriving | 1.925948 N·m | 1.800000 N·m | −0.125948 N·m |

Only 50:1 covers the requested rectangle. All three governing cases
occur at full extension with elbow acceleration +4 rad/s². Each
`shaft_curve_check` includes signed shaft torque and speed at the same
operating point. The curve applies symmetrically to shaft torque
magnitude and interpolates linearly between the supplied knots. Beyond
the last knot the result is `outside_speed_range`.

The supplied torque envelope must decrease or stay level with speed
magnitude. For this single moving joint, demand at fixed pose and
acceleration is constant within each nonzero speed direction. Thus the
largest magnitude in each direction bounds every interior curve knot.
Standstill is evaluated with its own transfer convention. This screen
assumes the specified curve applies to both driving and braking for the
duration of the modeled duty.

#### Rank eligible ratios by their least shaft torque headroom

Use the same curve, loads and nine poses. Replace the ratio list with
`--motor-ratios 40 41 42 43 44 45 46 47 48 49 50 51 52 53 54 55 56 57 58 59 60`.
Read `candidate.common_motion_motor_sizing.combined_selection`.
With the 69 N·m wrist, seven reductions qualify. In descending order of
their smallest available-minus-required shaft torque, they are
**51, 50, 52, 53, 54, 49 and 55**. The 51:1 option retains 0.117273 N·m
at full extension with elbow speed −2 rad/s, acceleration
+4 rad/s², shaft speed −102 rad/s. At that point the specified motor
provides 2.34 N·m and requires 2.222727 N·m including reserve.

With a 66 N·m wrist rating the same seven ratios still pass the elbow
shaft curve. The combined ranking is empty because wrist pitch exceeds
its specified joint output rating. The report identifies the failing
joint in `joints_requiring_upgrade` and preserves the shaft-only
`ratios_within_curve` list. These comparisons apply to the supplied
ratios and the illustrative torque envelope.

#### Apply separate available torque in braking

Keep the preceding 40 through 60 integer ratios and the primary motor
curve. For an illustrative 5% reduction in braking torque append:

```sh
--shaft-braking-curve-point 0 3.325 --shaft-braking-curve-point 50 3.04 \
  --shaft-braking-curve-point 100 2.28 --shaft-braking-curve-point 120 1.71
```

The eligible ratios and minimum shaft torque headroom become 50:1
(+0.017263 N·m), 49:1 (+0.005929 N·m) and 51:1 (+0.000273 N·m).
At 50:1, full extension and +4 rad/s², the shaft turns at −100 rad/s
and produces +2.057034 N·m. Applying the reserve gives 2.262737 N·m
required against 2.28 N·m available from the braking curve.

Negative shaft power selects the braking curve using total signed
motor torque, including rotor acceleration. Transmission transfer mode
still follows the output load, so the two modes may differ. Standstill
uses the primary curve's zero-speed rating. Each moving direction uses
its own sign of power and the active curve's speed domain. Both curves
are nonincreasing piecewise linear envelopes; the solver checks
acceleration endpoints on both sides of any net-power reversal since
shaft torque is monotone in acceleration. Neither curve is extrapolated.
With no separate braking curve the primary curve supplies both ratings.

#### Quantify remaining braking derating

In the preceding run, read each candidate's
`braking_derating.maximum_additional_reduction_fraction`. It is the
largest additional fractional cut to every ordinate of the supplied
braking curve that still covers the requested torque reserve. Use the
fraction against the already derated braking curve.

| Reduction | Further allowable cut | Governing shaft speed |
| ---: | ---: | ---: |
| 49:1 | 0.256642% | −98 rad/s |
| 50:1 | 0.757144% | −100 rad/s |
| 51:1 | 0.012299% | −102 rad/s |

At 50:1, the value follows from 1 − 2.262737125/2.28 at full extension
and +4 rad/s². The solver minimizes this fraction over braking points.
Equal demand and availability gives zero additional allowance. A
positive braking demand at zero rating is already insufficient.
Missing braking speed coverage, an insufficient braking envelope and
absence of braking each have a distinct status and no numeric allowance.
The separate `primary_curve_passes` and `primary_failure` fields retain
driving or stationary failures even when the braking allowance is positive.

#### Apply a mechanical shaft absorption limit

Add `--shaft-braking-power-limit-w 205.5` to the preceding nine-pose
study with the example 5% braking derating. The torque curves admit
49:1, 50:1 and 51:1. Their largest absorbed mechanical shaft powers are
205.307375, 205.703375 and 206.107375 W respectively. **Only 49:1**
meets the 205.5 W cap together with the shaft curves and all joint
ratings, leaving 0.192625 W of power headroom.

At 49:1 the governing posture is full extension, with joint speed
−2 rad/s and acceleration +4 rad/s². Net motor shaft torque
+2.094973 N·m at −98 rad/s gives signed mechanical power
−205.307375 W. Each candidate's `shaft_braking_power` record gives the
maximum of zero and minus the signed power, including rotor torque.
A case with no negative shaft power has a zero peak and no braking
witness. The calculation uses physical torque before the rating reserve.
Electrical bus voltage, regeneration efficiency and braking energy over
a duty cycle require additional drive or trajectory data.

#### Recover allowable signed speed from the mechanical absorption cap

In the same 205.5 W example, inspect each candidate's
`shaft_braking_power.power_only_speed_interval`. It intersects the
requested signed elbow speeds with the speeds allowed by this power
cap over all nine poses and elbow accelerations from −4 to +4 rad/s².

| Reduction | Minimum admissible elbow speed | Maximum within request |
| ---: | ---: | ---: |
| 49:1 | −2 rad/s | +1 rad/s |
| 50:1 | −1.9980226381537836 rad/s | +1 rad/s |
| 51:1 | −1.9941062273712795 rad/s | +1 rad/s |

For 50:1, full extension at +4 rad/s² governs reverse rotation. Its
+2.057034 N·m shaft torque corresponds to 102.851688 W per rad/s of
reverse elbow speed. Dividing 205.5 W by that coefficient gives the
speed magnitude ceiling. For a fixed speed direction in this
single-moving-axis model, torque is independent of speed magnitude.
The analysis uses the largest braking coefficient across poses and
acceleration endpoints for each direction and rounds active speed
bounds inward. A direction with no braking retains its requested range.
Rerun the complete curve and joint-output screen with any revised speeds
before accepting a drive combination.

#### Estimate rest-to-rest time for a reverse elbow stroke

Append `--travel-rad -1.5` to the nine-pose 205.5 W study. Read
`shaft_braking_power.power_only_rest_to_rest` on each ratio. With
accelerations from −4 to +4 rad/s², every candidate reaches its reverse
speed limit before deceleration.

| Reduction | Peak elbow speed | Acceleration | Cruise | Deceleration | Estimated minimum time |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 49:1 | −2.000000 rad/s | 0.500000 s | 0.250000 s | 0.500000 s | 1.250000 s |
| 50:1 | −1.998023 rad/s | 0.499506 s | 0.251237 s | 0.499506 s | 1.250248 s |
| 51:1 | −1.994106 rad/s | 0.498527 s | 0.253690 s | 0.498527 s | 1.250743 s |

For shorter moves the speed ramps meet before the speed cap and the
velocity profile is triangular. A finite nonzero move from rest needs
zero within the allowed speed range, speed in the requested direction
and acceleration capability of both signs. Each duration is the
kinematic minimum under the chosen signed acceleration range and the
sampled power-only speed window, with instantaneous acceleration
switches. It assumes those bounds throughout the stroke. It does not
establish continuous-path clearance, joint travel, actuator torque,
jerk or controller feasibility. The combined drive verdict for the
original requested rectangle remains available separately.

#### Verify available joint travel from each starting pose

The same `--travel-rad -1.5` command reports `joint_travel_check` once
for all ratios. The model elbow limits are −3.14 and +3.14 rad. The
requested monotone reverse stroke fits all nine starting configurations.
From the folded start the elbow moves from −1.4 to −2.9 rad, leaving
0.24 rad before the negative stop. From full extension it moves from
0 to −1.5 rad. Each pose record includes both angular endpoints and the
available travel magnitude in each direction.

The common signed stroke range is approximately −1.74 to +3.14 rad.
The folded start sets the negative boundary and the extended start sets
the positive boundary. For example, changing only `--travel-rad` to
`-1.8` would take the folded elbow to −3.2 rad, outside its lower limit.
The per-ratio timing calculation remains a kinematic estimate. Use
the separate joint travel verdict to check angular reachability.
Collision clearance and actuator capability along the actual stroke
require their own checks.

#### Check continuous tool-tip height during the stroke

Append `--tip-floor-height-m 0` to the same `--travel-rad -1.5`
command. The arm model uses world +Y as up. Its tool tip is the origin
of the rigid tool frame. Although all nine strokes fit the elbow joint
limits, the tip reaches **−0.255942 m** from the extended start at elbow
angle −1.5 rad. A horizontal floor at world Y = 0 therefore fails.

The folded start demonstrates why endpoints alone are insufficient.
The tip starts at +0.115906 m, ends at −0.085097 m, and reaches
**−0.109038 m** at elbow angle −2.544736 rad. A floor at −0.10 m clears
both endpoints and is crossed between them. Inspect
`tool_tip_height_check.poses.folded` for the angle and world coordinates.

For each valid starting pose, the other joints remain fixed. The tool
origin then rotates about the moving joint's world axis. Its height is
a constant plus a cosine and sine of joint travel. The solver evaluates
forward kinematics at both endpoints and any interior minimum. Strokes
outside joint travel are marked unevaluated. The threshold applies only
to this point. Attached tools, workpieces, link solids, deformation and
obstacle geometry need separate clearance checks.

#### Sweep the stock envelope against the floor

On the preceding nine-pose run set `--travel-rad -.35 --tip-floor-height-m 0`
and add `--stroke-envelope-link forearm`. The minimum tool-origin height
over the nine strokes is +1.539480 mm. The baseline 70 × 50 mm forearm
reaches +60.385556 mm. The taller 76 × 43 mm forearm reaches +57.567438 mm
at full extension followed by −0.35 rad of elbow rotation. A governing
candidate corner in link-local coordinates is (165.461538, −38, −21.5) mm.

Now also append `--stroke-envelope-link wrist_roll_body --stroke-envelope-link wrist_pitch_body --stroke-envelope-link tool_flange`.
The distal tool flange reaches **−23.402386 mm** from
the primary start at elbow angle −1.35 rad. Its local corner is
(80.5, −20, +20) mm. The rigid flange envelope intersects the horizontal
floor even though the tool origin clears it.

Read `baseline.link_envelope_height_check` and
`candidate.link_envelope_height_check`. Link-local box dimensions follow
the exported collision geometry. X spans zero through link length, Y
spans ±half the section height and Z spans ±half the section width.
A plane attains its minimum over a box at a vertex. Each moving vertex
follows a circular arc, so the calculation checks both endpoints and
the interior height minimum. Upstream links stay fixed. The output
covers only the named rigid outer envelopes. The stock walls, attached
workpiece and tool, fasteners, elastic deformation and other obstacles
do not receive separate contact checks.

#### Sweep the attached tool and workpiece against the floor

In the nine-pose elbow study set `--travel-rad -.27 --tip-floor-height-m 0`
and append both geometry records as shown below.

```sh
--attachment-box tool .051 0 0 .102 .04 .04 \
  --attachment-box workpiece .08 .04 .02 .08 .08 .08
```

Each named rigid box is axis-aligned in the tool frame. The six values
are center XYZ followed by full X, Y and Z side lengths, all in metres.
Geometry centers and dimensions are independent of the separately
specified point masses and centers of mass. The Python keyword
`attachment_boxes` accepts a list of seven-item tuples in the same order.

The tool origin stays 27.276727 mm above the floor, but the attached
tool reaches −26.308435 mm and the workpiece reaches **−30.595883 mm**.
Both minima occur from the primary start at elbow angle −1.27 rad.
The governing workpiece corner is at tool-local (120, 0, 60) mm and
world (602.494848, −30.595883, 79.850637) mm.
`attachment_height_check` records the governing box and corner for each
start and for the complete set. Its floor verdict covers the continuous
single-joint rotation of the specified boxes. A start whose stroke
exceeds a joint limit is marked unevaluated.

The illustrative boxes overlap near the grasp. They are independent
outer bounds for a plane test. They do not define mating surfaces or
establish grasp feasibility. Use measured tool and part dimensions
for a specific assembly.

#### Shorten a stroke to maintain floor clearance

Repeat the −0.27 rad, nine-start example with the tool and workpiece
boxes, and include all four distal outer envelopes. Use
`--tip-floor-height-m 0 --size-floor-travel --floor-clearance-m .005`.
The target is 5 mm above world Y = 0. Under
`candidate.floor_limited_travel`, the admissible signed prefix is
**−0.18975257420326339 rad**. At the primary start the workpiece corner
(120, 0, 60) mm in the tool frame reaches 5 mm height at elbow angle
−1.1897525742 rad. The next longer representable prefix fails in the
model. Rounding inward to −0.1897 rad retains a
small additional numerical margin.

Every trial prefix checks joint travel and the continuous minimum over
the tip and all selected corners from every start. A later recovery
above the floor cannot restore a prefix that already intersects it.
An initially invalid configuration has no admissible prefix, including
zero. A full passing request is returned unchanged. Angular resolution
here is numerical. Clearance uncertainty, unmodeled geometry and
compliance must be accounted for separately.

#### Retain the full stroke by raising the rigid mount

The same `--size-floor-travel --floor-clearance-m .005` run reports
`full_stroke_vertical_mount_lift` under each design's
`floor_limited_travel`. To retain −0.27 rad from all nine starts, the
minimum upward translation is **35.5958833 mm**. The primary workpiece
corner otherwise reaches −30.5958833 mm. Raising the entire assembly
36 mm gives a minimum world height of +5.4041167 mm, or 0.4041167 mm
above the specified 5 mm clearance.

This translation raises every modeled point equally throughout the
stroke. The reported lift rounds upward and is zero when the original
mount already meets the clearance. If any requested stroke exceeds an
angular limit, the report identifies that starting pose and returns no
finite lift. The result sizes the vertical displacement of the complete
rigid mount. Lengthening a link changes the kinematics and loads.
Bracket strength, stiffness and mounting stability require a separate
design assessment.

#### Recover the original world endpoints after raising the mount

To investigate the preceding 36 mm lift, add `--mount-lift-reach-m .036`
to the nine-start `--travel-rad -.27` study. For each joint-range-valid
stroke the solver retains the original world tool-origin endpoint,
translates that target into the raised base frame and solves for all six
joint angles. The original endpoint configuration seeds a damped
least-squares position solve with joint limits and a 200-iteration cap.

Eight of the nine endpoints recover within 1 µm, each in four iterations.
The extended target lies **602.842681 mm** from the translated shoulder
at (0, 186, 0) mm. The remaining joint-origin spans plus the terminal
tool offset sum to **600 mm**. The triangle inequality therefore puts
this target at least 2.842681 mm outside the reach sphere. The seeded
solve has a 2.999945 mm verified residual after 200 iterations. Inspect
`mount_lift_endpoint_reach.poses` for world targets, reached positions,
joint angles and residuals. An unresolved target inside the sphere requires further analysis. The result covers tool-origin position only.
Tool orientation, the path to each recovered pose, and floor clearance
of the changed configurations require independent checks.

#### Compare forearm lengths for the raised-mount endpoints

On the preceding 36 mm lift case append
`--forearm-length-changes-m .003 .005 .010`. The baseline forearm is
165.461538 mm long. Each candidate adds the specified change to the
forearm stock length and to the wrist roll joint's forearm-local X
origin. The original nine world targets remain fixed across candidates.

| Added forearm length | Shoulder reach bound | Endpoints within 1 µm | Largest position residual |
| ---: | ---: | ---: | ---: |
| 0 mm | 600 mm | 8/9 | 2.999945 mm |
| 3 mm | 603 mm | 9/9 | 0.611148 µm |
| 5 mm | 605 mm | 9/9 | 0.024702 µm |
| 10 mm | 610 mm | 9/9 | 0.291197 µm |

The smallest tested extension that recovers every endpoint is 3 mm.
Under `mount_lift_forearm_length_study.candidates`, each row records
the actual length, downstream origin, recovered configurations, joint
limit checks and per-target residuals. Solver residuals within tolerance
are numerical termination values. These comparisons check position
kinematics only. The original arm remains the subject of the motion and
load reports. The longer stocks need new structural, actuator, swept
clearance and path checks before selection.

#### Recover an endpoint with floor constraints and an orientation preference

Repeat the nine-start 36 mm lift and forearm-length study with the four
distal stock envelopes and the tool and workpiece boxes above. Use
`--forearm-length-changes-m .003 .004 .005 .010` and add
`--floor-aware-endpoint-ik --tip-floor-height-m 0 --floor-clearance-m .005`.
The original world tool-origin positions remain the targets. A local
constrained solve seeks joint-limited configurations with at least 5 mm
of height for the tool origin and every selected box corner. Among
candidate solutions it favors the original tool-frame orientation.

| Forearm extension | Endpoints recovered with clearance | Extended start |
| ---: | ---: | --- |
| 0 mm | 8/9 | Original target outside reach bound |
| 3 mm | 8/9 | Local solve unresolved, 0.482888 mm position residual |
| 4 mm | 9/9 | Recovered, 6.034623° frame deviation |
| 5 mm | 9/9 | Recovered, 6.034623° frame deviation |
| 10 mm | 9/9 | Recovered, 6.034623° frame deviation |

The 5 mm candidate's largest orientation change is 25.856027° at
the primary endpoint. Its position-only study also remains available.
Read `endpoint_reach.floor_aware_ik.poses` for each returned
configuration, positional residual, minimum height, governing point
and frame-angle deviation. The solver starts at the position-only IK
result and runs at most 100 constrained iterations. Acceptance rechecks
joint angles, a 1 µm position tolerance and the specified floor
clearance. An unresolved local solve can have other solutions. A
verified endpoint still requires a separately checked approach path.

#### Gate recovered endpoints on permissible tool rotation

Use the same nine starts, stock and attachment boxes, 36 mm lift and
5 mm floor clearance. Set `--forearm-length-changes-m .004` and add
`--endpoint-orientation-tolerance-rad .17453292519943295` for a 10°
maximum change from each original endpoint frame. Repeat with
`.4537856055185257` for 26°.

| Tool-frame tolerance | Position and floor recovered | Recovered configurations within angle tolerance |
| ---: | ---: | ---: |
| 10° | 9/9 | 2/9 |
| 26° | 9/9 | 9/9 |

At 10°, only the extended start and the first quarter-step toward
folded pass. The primary endpoint changes orientation by 25.856°.
The gate accepts equality and reports signed angular headroom on each
recovered configuration. Read `floor_aware_ik.orientation_gate`
alongside `all_endpoints_recovered`. An endpoint without a position
and clearance witness is listed as unevaluated for orientation. An
over-tolerance configuration records the computed angle. The local
search does not exclude a different configuration with a smaller angle.

#### Distinguish a geometrically excluded orientation tolerance

In the 4 mm extension, 36 mm lift example, the 10° limit allows two
endpoint witnesses. At each of the other seven targets at least one
attachment corner cannot clear 5 mm even in its most favorable
orientation. At the primary target, the tool-local corner
(102, −20, +20) mm reaches at most −9.642187 mm. This includes the
full 1 µm position tolerance in the upward direction. The shortfall is
at least 14.642187 mm, and that corner alone requires at least 18.264090°
of rotation. The recovered configuration uses 25.856°.

For a corner of radius (r) and initial angle (b) to world up, a
frame rotation capped at (t) gives a maximum vertical projection of
`r * cos(max(0, b - t))`. Add the target height and allowed positional
error to bound the corner's attainable height. A scale-dependent
roundoff guard expands this upper bound before an exclusion is reported.
Each corner is optimized independently, so passing every bound does
not establish a common feasible orientation or joint configuration.
Inspect `attachment_orientation_bound` for the governing height and
angle witnesses, and `geometrically_excluded_by_attachment` for the
affected starts. Link boxes, joint limits and paths need their own checks.

#### Compare alternative tool and grip geometry at fixed tool targets

Use the 4 mm forearm extension, 36 mm lift, 5 mm floor clearance, 10°
orientation tolerance and four distal link envelopes from the preceding
study. From the repository root, add the following option.

```sh
--attachment-layouts projects/manipulator/endpoint_attachment_layouts.json
```

The JSON object maps each layout name to its complete list of named
tool-frame boxes. Python accepts the same mapping as `attachment_layouts`.
Each candidate has its own geometry and uses the same original world
tool-origin targets and the same orientation references.

| Layout | Accepted starts | Geometrically excluded | Unresolved |
| --- | ---: | ---: | ---: |
| Original tool and grip | 2 | 7 | 0 |
| Shorter, narrower tool with original grip | 7 | 2 | 0 |
| Shorter tool with raised grip | 8 | 0 | 1 |
| Shorter tool with contacting grip | 8 | 0 | 1 |

The original 102 × 40 × 40 mm tool becomes 50 × 24 × 24 mm. The raised
grip moves the workpiece center to (40,65,0) mm, leaving a 13 mm gap
between the box faces. It is a clearance sensitivity example. The
contacting layout sets the center to (40,52,0) mm so both faces meet
at tool-local Y = 12 mm. Both give a 17.979° primary witness. Neither
produces a verified 10° primary configuration. Face contact alone does
not establish a load-bearing grip.

Read `endpoint_reach.attachment_layout_study` for the status, accepted,
excluded and unresolved starts, and the detailed endpoint witnesses.
A layout is feasible when every start has an accepted witness. One
geometric exclusion rules it out for the complete set. Otherwise, a
missing witness leaves it unknown. This comparison changes the box
geometry only. Moving a grip changes the world workpiece placement.
The input masses and centers of mass, and the resulting load estimates,
are carried through unchanged. Recalculate loads with the proposed
physical grip before making a structural or actuator decision.

#### Offset grip and reduced flange

Keep the preceding study's forearm override and replace its layout file
with the following options.

```sh
--compare-section tool_flange .032 .032 .004 \
--attachment-layouts projects/manipulator/offset_grip.json
```

This example uses a 50 × 20 × 20 mm tool centered at (25, 11, 0) mm.
Its upper face meets the 80 mm cube at local Y = 21 mm. At the same
tool pose the cube center moves by (−70, +21, −20) mm in tool coordinates
relative to the original example. All nine endpoints satisfy the 10°
limit and the 5 mm clearance requirement. The primary flange corner
has the smallest clearance, 6.734 mm. The result covers endpoint
geometry only. The new flange section, fastening interface, load path,
workpiece targets and connecting trajectories require separate checks.

#### Calculate holding torque with the proposed grip's mass centers

For the nine-start 36 mm lift, +4 mm forearm, 5 mm clearance and 10°
endpoint study, specify the offset layout, its separate load record and
the modified stock using the following options.

```sh
--attachment-layouts projects/manipulator/offset_grip.json \
--attachment-layout-loads projects/manipulator/offset_grip_loads.json \
--compare-section forearm .076 .043 .0036 --compare-section tool_flange .032 .032 .004
```

The `offset_grip` load record specifies 0.5 kg at tool-local (25,11,0) mm
and 20.6 kg at (10,61,0) mm. Every recovered endpoint uses its own joint
angles and the actual selected length, section masses and gravity
moments. No box dimensions are used to infer mass or center of mass.
The additional joint holding ratings include the specified 1/11 reserve.

| Joint | Governing start | Signed holding torque | Required output rating | Supplied rating |
| --- | --- | ---: | ---: | ---: |
| Base yaw | All | 0 N·m | 0 N·m | 10 N·m |
| Shoulder | Extended | +129.719965 N·m | 142.691961 N·m | 190 N·m |
| Elbow | Extended | +88.311163 N·m | 97.142279 N·m | 135 N·m |
| Wrist roll | Primary | −6.028796 N·m | 6.631675 N·m | 15 N·m |
| Wrist pitch | Extended | +37.637209 N·m | 41.400930 N·m | 69 N·m |
| Tool roll | Primary | −5.165642 N·m | 5.682206 N·m | 15 N·m |

All nine endpoints pass geometry and static holding. Read the length
candidate's `endpoint_reach.attachment_layout_study.offset_grip.static_holding`.
Lowering only the shoulder rating to 140 N·m retains the geometry
witnesses and fails holding. A missing recovered pose is marked skipped
and prevents an all-start holding verdict. Each load record covers the
named layout only. Acceleration loads, grip contact forces, bending and
the intervening paths require their own analysis.

#### Check gravity stress and bending at recovered grip endpoints

On the preceding explicit-load `offset_grip` run append
`--forearm-stress-limit-pa 7000000 --tool-bending-limit-m .00037 --tcp-bending-limit .1 0 0 .00037`.
These checks use the actual 76 × 43 × 3.6 mm forearm extended by 4 mm,
the 32 × 32 × 4 mm flange, each recovered joint configuration and the
layout's separate 0.5 kg tool and 20.6 kg payload centers. The mounting
translation does not change the gravity forces at a fixed configuration.

| Model quantity | Maximum | Specified limit | Headroom |
| --- | ---: | ---: | ---: |
| Forearm root normal stress | +5.656571 MPa | 7 MPa | 1.343429 MPa |
| Tool-origin transverse bending displacement | 258.638188 µm | 370 µm | 111.361812 µm |
| Tool-local (100,0,0) mm point displacement | 319.093098 µm | 370 µm | 50.906902 µm |

The extended endpoint governs all three quantities. Its forearm root
peak is tensile at the +Y, −Z corner. All nine starts meet the specified
limits. Tightening just the working-point limit to 300 µm causes a
structural failure while geometry and holding torque still pass.

Read `static_structure.poses` and `static_structure.worst` on the
layout candidate. With `--gravity-structure` alone the report gives
stress and displacement without an allowable-based verdict. The beam
model includes distributed tube weight, distal loads and rotation of the
rigidly mounted working point. It evaluates gravity-induced bending at
the recovered endpoints. Dynamic stress, joint flexibility and elastic
clearance along the approach require separate analyses.

#### Check nominal stock and two specified wall deviations on recovered endpoints

On the explicit-load, +4 mm forearm study above add
`--layout-forearm-wall-case-m .003 -.0002 .0002 --layout-forearm-wall-case-m .0032 -.0002 .0002`.
The forearm outer dimensions, length, attachment geometry and recovered
joint angles stay fixed. Each actual wall changes the hollow section,
its stiffness and mass. Gravity moments, holding ratings and transverse
bending are recalculated for every recovered endpoint.

| Nominal ± deviation | Actual wall | Root stress | 100 mm TCP displacement | Shoulder rating needed |
| --- | ---: | ---: | ---: | ---: |
| 3.0 ±0.2 mm | 2.8 mm | 7.003801 MPa | 348.348 µm | 142.466 N·m |
| Either option | 3.0 mm | 6.598680 MPa | 339.539 µm | 142.523 N·m |
| Either option | 3.2 mm | 6.244790 MPa | 331.852 µm | 142.580 N·m |
| 3.2 ±0.2 mm | 3.4 mm | 5.933097 MPa | 325.088 µm | 142.636 N·m |

All tabulated maxima occur at the recovered extended endpoint.
Nominal 3.0 mm passes, but its 2.8 mm case exceeds the 7 MPa stress
limit by 3.801 kPa. The 3.2 mm option adds 19.293 g at nominal and
meets the supplied holding, stress and displacement limits at all
three evaluated walls. Read `static_wall_study.options` for actual
section masses, per-wall pass flags, governing joint loads and
structural witnesses. These are discrete wall cases. The study does
not establish an extremum over intermediate thicknesses or evaluate
an unsampled manufacturing distribution.

`passing_nominal_walls_m` covers holding and only the structural limits
supplied by the caller at the recovered poses. For a decision that also
requires verified geometry, root stress and bending, use
`fully_verified_nominal_walls_m`. This list requires all starts to pass
the layout geometry checks (including orientation when specified), all
holding ratings, an explicit stress limit and at least one explicit
bending limit at all three stock cases. The report identifies omitted
stress or bending limits and preserves the separate geometry status.

#### Check startup output torque on the recovered layout

Keep the offset-grip loads, 4 mm forearm extension, 36 mm mount lift,
32 × 32 × 4 mm flange and nine recovered endpoints from the static study.
Use `--joint j3_elbow --size-acceleration-range -4 4 --layout-startup-torque`
and `--layout-forearm-wall-case-m .0031 -.0002 .0002`. Each case starts
at zero joint speed, with only the elbow accelerating. The signed
holding torque comes from the recovered configuration. The acceleration
term includes the actual arm inertia column and two distinct point
inertias, one at each specified tool-frame center.

| Actual forearm wall | Required shoulder rating | Required elbow rating |
| ---: | ---: | ---: |
| 2.9 mm | 167.127069 N·m | 113.991069 N·m |
| 3.1 mm | 167.186124 N·m | 114.008889 N·m |
| 3.3 mm | 167.244738 N·m | 114.026575 N·m |

The recovered extended endpoint at +4 rad/s² governs both axes in these
three wall cases. For the 3.3 mm wall, shoulder torque is +107.246951
N·m at −4 rad/s² and +152.040671 N·m at +4 rad/s², before the 1/11
rating reserve. The 190 N·m shoulder passes. Reducing it to 160 N·m
retains the static qualification but fails startup.

Read `startup_torque` on the layout or on each actual wall case. The
separate `static_and_startup_verified_nominal_walls_m` list requires
all static qualifications and all zero-speed output ratings at all
three walls. The acceleration interval is covered at each recovered
pose because torque is affine in signed acceleration. This calculation
does not determine transient structural stress, vibration, or behavior
between the recovered poses.

#### Start the shoulder and elbow together

Repeat the 3.1 ±0.2 mm offset-grip startup study and append
`--layout-joint-acceleration j2_shoulder -3 3`. The primary elbow
retains its −4 through +4 rad/s² range. All joints start at zero speed.
Each added joint supplies its own signed acceleration interval. Each
output sees the sum of the corresponding inertia-matrix columns times
their accelerations, plus the signed holding torque.

| Actual wall | Minimum shoulder rating | Minimum elbow rating |
| ---: | ---: | ---: |
| 2.9 mm | 194.098250 N·m | 132.465110 N·m |
| 3.1 mm | 194.162413 N·m | 132.484621 N·m |
| 3.3 mm | 194.226095 N·m | 132.503984 N·m |

The recovered extended pose with shoulder +3 and elbow +4 rad/s²
governs both outputs. The 190 N·m shoulder fails the coupled start,
while the 135 N·m elbow passes. Raising the shoulder rating to 195 N·m
passes all three wall cases with the other ratings unchanged. The
single-axis startup and static checks retain their separate results
when run with their respective inputs.

For each actual wall, the report gives the minimum and maximum signed
torques and all governing acceleration corners for each output. The
nominal option's `startup_governing_by_joint_across_walls` identifies a
governing wall and pose per joint. The corner check is exact for the
affine zero-speed rigid-body model with independent acceleration ranges.
It adds no nonzero-speed, structural dynamics or trajectory qualification.

#### Keep the shoulder rating and reduce its startup acceleration

Append `--size-layout-acceleration j2_shoulder` to the coupled 190 N·m
shoulder example above. With the elbow free to start anywhere from −4
to +4 rad/s², the shoulder can start anywhere from −3 to
+2.530109418912165 rad/s² at all nine recovered poses and all three
specified walls. At the upper limit the extended pose, 3.3 mm wall
and +4 rad/s² elbow acceleration exhaust the shoulder's usable rating.
The lower boundary comes from the requested −3 rad/s².

Read `common_startup_joint_interval` on the nominal wall option or
`startup_torque.requested_joint_interval` for one wall. Sizing intersects
all six output ratings with the requested acceleration bounds, keeping
the specified reserve and every other joint's full signed acceleration
range. The calculation rounds the final bounds inward. A missing
recovered pose gives `unassessed_poses`. The original ±3 rad/s² request
retains its failed startup verdict. These limits apply at zero speed
and the evaluated poses and wall thicknesses.

For a forward replay, replace the shoulder input with
`--layout-joint-acceleration j2_shoulder -3 2.530109418912165`.
The resulting shoulder rating requirement is 190.0 N·m. The 3.1 mm
nominal stock then appears in `static_and_startup_verified_nominal_walls_m`.

#### Reduce both joint accelerations in the same proportion

Append `--size-layout-acceleration-scale` to the coupled startup example
with a 190 N·m shoulder, elbow ±4 rad/s² and shoulder ±3 rad/s².
Across all nine recovered endpoints and the 2.9, 3.1 and 3.3 mm walls,
the admissible common scale runs from 0 to **0.9181273362319293**.
The extended pose at 3.3 mm governs the shoulder output when both
accelerations are positive. To replay that boundary, supply
`--size-acceleration-range -3.6725093449277173 3.6725093449277173` and
`--layout-joint-acceleration j2_shoulder -2.7543820086957878 2.7543820086957878`.

The wall option records `common_startup_acceleration_scale_interval`.
Each actual wall also records `startup_torque.acceleration_scale_interval`.
At every acceleration corner the calculation multiplies the inertial
torque by the scale and adds gravity at its original value. It intersects
all output-rating constraints with [0, 1] and rounds the bounds inward.
One-sided acceleration requests can counteract gravity and yield a
positive minimum scale. Missing recovered poses leave the scale
unassessed. The original startup verdict still refers to the full
requested accelerations. This is a zero-speed output-torque study.

#### Forearm root stress when the shoulder and elbow start together

Append `--layout-startup-forearm-stress-limit-pa 7000000` to the 190 N·m
coupled startup example with elbow ±4 and shoulder ±3 rad/s². The
76 × 43 mm forearm carries the separate 20.6 kg workpiece and 0.5 kg
tool at the centers specified in the offset-grip load file.

| Actual wall | Peak gravity stress | Peak gravity plus startup inertia |
| ---: | ---: | ---: |
| 2.9 mm | 6.7942 MPa | 9.2530 MPa |
| 3.1 mm | 6.4160 MPa | 8.7378 MPa |
| 3.3 mm | 6.0841 MPa | 8.2857 MPa |

All three walls exceed the illustrative 7 MPa startup limit. The
extended pose governs at shoulder +3 and elbow +4 rad/s². The 2.9 mm
wall carries 72.94 N axially and −120.42 N·m about local Z. Its
outer corner at local Y = +38 mm, Z = −21.5 mm reaches +9.2530 MPa
in tension. Raising the shoulder rating to 195 N·m passes the six
actuator checks at all three walls. The 7 MPa section limit still
rejects the stock. The torque rating reserve applies to the actuator check.

Read `startup_forearm_root_stress_across_walls` on the wall option for
the physical witness and margin. The screen resolves the outboard
gravity and inertial wrench at the root, including each tube's
rotational inertia and both point loads. Signed axial and biaxial
bending stress are affine in acceleration at each physical corner,
so the acceleration-box corners cover the specified ranges at each
recovered pose. The combined stock verdict includes this limit when
supplied. The acceleration-sizing reports continue to use joint
output ratings alone. The section model covers nominal root normal
stress at zero speed. Local stress concentrations, torsional shear,
vibration, dynamic amplification and fatigue require separate analyses.

#### Equivalent startup displacement at the working point

For the 195 N·m shoulder and the same coupled acceleration ranges, add
`--layout-startup-tcp-bending-limit .1 0 0 .00037`. The point lies
100 mm along tool-local X and the illustrative tolerance is 370 µm.

| Actual wall | Gravity-only displacement | Equivalent startup displacement |
| ---: | ---: | ---: |
| 2.9 mm | 343.79 µm | 468.67 µm |
| 3.1 mm | 335.57 µm | 457.44 µm |
| 3.3 mm | 328.36 µm | 447.61 µm |

The extended pose with elbow +4 and shoulder +3 rad/s² governs. On
the 2.9 mm wall, the displacement exceeds the tolerance by 98.67 µm.
Read `startup_tcp_bending_across_walls` for the wall, pose, acceleration
corner and displacement vector in world axes. Each wall also reports
`startup_torque.tcp_bending`. An input limit participates in combined
stock qualification. With a 10 MPa startup stress allowance, the six joint
ratings and root stress pass at all walls. The 370 µm working-point
limit still rejects this stock.

At each cut the model resolves gravity and rigid-body inertia on the
remaining tube and all downstream bodies. Three Gauss points per
uniform upper-arm and forearm tube integrate the bending curvature and
its lever arm to the working point. At zero speed with prescribed
accelerations the moment is at most cubic along each span, and the
lever arm is linear. Displacement is affine in the accelerations, so
the largest vector norm occurs at an acceleration-box corner.

This is a linear elastic, quasi-static estimate under equivalent
inertial loads at the recovered poses. Transient response depends on
the acceleration history, modal frequencies and damping. The model
also omits shear deformation, axial elongation, torsion and joint
compliance. The three specified walls are evaluated separately.

#### Select the lightest stock meeting the coupled startup requirements

Use the offset-grip study above with a 210 N·m shoulder, a 145 N·m elbow,
a 7 MPa forearm startup stress limit and a 370 µm startup working-point
allowance. Replace the ratings and wall-case arguments with the following
and retain the static, geometry, pose, load, and coupled acceleration inputs.

```sh
--limits-nm 10 210 145 15 69 15 \
--layout-startup-forearm-stress-limit-pa 7000000 \
--layout-startup-tcp-bending-limit .1 0 0 .00037 \
--layout-forearm-wall-case-m .0031 -.0002 .0002 \
--layout-forearm-wall-case-m .0045 -.0002 .0002 \
--layout-forearm-wall-case-m .0050 -.0002 .0002 \
--layout-forearm-wall-case-m .0060 -.0002 .0002 \
--layout-forearm-wall-case-m .0070 -.0002 .0002 \
--layout-forearm-wall-case-m .0072 -.0002 .0002
```

| Nominal wall (mm) | Nominal forearm mass (kg) | Required shoulder rating (N·m) | Peak startup root stress (MPa) | Peak startup TCP displacement (µm) |
| ---: | ---: | ---: | ---: | ---: |
| 3.1 | 0.3164 | 194.23 | 9.253 | 468.67 |
| 4.5 | 0.4479 | 194.66 | 6.666 | 412.44 |
| 5.0 | 0.4932 | 194.81 | 6.114 | 400.51 |
| 6.0 | 0.5810 | 195.10 | 5.305 | 383.11 |
| 7.0 | 0.6651 | 195.37 | 4.744 | 371.13 |
| **7.2** | **0.6815** | **195.43** | **4.653** | **369.18** |

The 3.1 mm option exceeds both startup structural limits. The next
four fail working-point displacement alone. Increasing the nominal
wall from 7.0 to 7.2 mm adds 16.40 g and gives 0.82 µm of modeled
displacement margin. The shoulder has the highest required-to-rated
torque ratio across the six joints. Its highest demand occurs at the
thicker wall endpoint. Peak stress and displacement occur at the thinner
endpoint. All three measurements govern at the extended pose.

Read `static_wall_study.startup_stock_selection` for each candidate's
governing measurements, signed margins and rejection reasons. Selection
minimizes nominal forearm mass among the supplied candidates that pass
geometry, static holding and bending/stress checks, startup joint
ratings, startup forearm root stress and startup working-point bending.
Absent structural limits produce `incomplete_requirements`; an empty
qualified set produces `no_match`. Qualification covers the recovered
poses and three discrete thicknesses per stock option.

#### Compare outer profiles with independent floor-aware recovery

Repeat the offset-grip startup study with a 195.5 N·m shoulder,
145 N·m elbow, 7 MPa stress ceiling and 370 µm limit on the 100 mm
working point. Replace the wall-case arguments with these stock options.
Each row gives height, width, nominal wall, minimum wall deviation and
maximum wall deviation, all in metres.

```sh
--limits-nm 10 195.5 145 15 69 15 \
--layout-profile-m .076 .043 .0072 -.0002 .0002 \
--layout-profile-m .082 .043 .0050 -.0002 .0002 \
--layout-profile-m .086 .048 .0045 -.0002 .0002
```

The floor-aware solver rebuilds the forearm envelope for each
height–width pair. It retains the target world positions, selected
attachment layout, other link sections, joint limits, and supplied
orientation tolerance. It always includes the forearm among the
modeled floor-clearance bodies. Within one outer profile, wall
thickness leaves the outer envelope unchanged, so the reference
poses can be shared across that profile's wall cases.

For the 4 mm longer forearm on the 36 mm raised mount, all nine
endpoints recover within the specified geometry limits.

| Forearm nominal H × W × wall (mm) | Forearm mass (kg) | Required shoulder rating (N·m) | Startup root stress (MPa) | Startup TCP bending (µm) | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| 76 × 43 × 7.2 | 0.6815 | 195.43 | 4.653 | 369.18 | Pass |
| 82 × 43 × 5.0 | 0.5203 | 194.90 | 5.445 | 377.13 | TCP limit exceeded |
| 86 × 48 × 4.5 | 0.5090 | 194.87 | 5.143 | 366.02 | Lightest passing |

The 86 × 48 mm profile saves 172.50 g against the passing 76 × 43 mm
stock. The tool flange governs floor clearance at the primary pose for
all three sections, with 1.734 mm remaining above the specified clearance.
The unchanged-length group has no qualifying option because it cannot
recover every required endpoint. Endpoint floor checks apply only to
the selected link boxes, attachments and tool tip. Intermediate motion,
self-clearance, packaging interfaces and supplier availability are
outside this comparison.

The command returns a compact `comparisons` list by layout and forearm
length change. Each candidate includes the actual thicknesses, endpoint
geometry status, clearance witness and existing mass, torque, stress
and bending checks. `selected` identifies the lightest passing stock
within that group. The Python entry point is `compare_startup_profiles`.

#### Check floor clearance between recovered poses

Append `--layout-clearance-segment extended folded 200` to the outer
profile comparison. The solver takes the two accepted endpoint IK
solutions for each profile, layout and length. It linearly interpolates
their six signed joint coordinates and evaluates forward kinematics at
201 points including both endpoints. At each point it checks the tool
tip, each selected link's outer-box corners, and all attachment corners
against the same floor height and margin used for endpoint recovery.

For the 86 × 48 × 4.5 mm forearm, 4 mm longer and mounted 36 mm higher,
the lowest sampled point is a tool flange corner at sample 138/200.
Its world height is 9.57022 mm, leaving 4.57022 mm above the required
5 mm. The candidate remains selected. The original-length design has
no accepted extended endpoint; this segment is unassessed.

Read `geometry.inter_pose_floor.segments` on a candidate for the minimum,
fraction, joint angles, body and local corner. Repeat the option to
specify another segment. The existing 256-pose study budget applies to
the sum of the requested segment sample counts. A sampled violation
or unavailable endpoint prevents selection when this check is requested.
`sampled_clear` applies to the evaluated grid. Clearance at unsampled
configurations and behavior under loaded elastic deflection require
separate analysis.

#### Bound floor clearance over an entire joint-linear move

Append both `--layout-clearance-segment extended folded 200` and
`--require-continuous-layout-clearance` to the profile comparison. For
the 86 × 48 × 4.5 mm forearm with 4 mm added length, the 201 samples
give a minimum flange height of 9.570216 mm. The interpolation error
allowance is 0.023161 mm. The resulting lower bound on height throughout
this move is **9.547054 mm**, or **4.547054 mm above** the required
5 mm. The original-length group's missing extended pose leaves the
move unassessed.

For normalized motion progress, let S be the sum of absolute joint
angle changes in radians. Let B be the sum of the fixed interjoint
translation lengths plus the largest local corner radius. For a
tool-frame corner the radius includes the tool offset in the same
rotating frame. Constant base and mount translations drop out of the
derivatives. A corner position is a sum of rotated offsets. Applying
the product rule twice bounds each rotation product's second derivative
by S², so the absolute curvature of a corner's height is at most B S².
Between adjacent samples the difference from linear height interpolation
is at most B S²/(8 n²), where n is the number of equal intervals.
Subtracting that error from the lowest sample covers every corner and
every progress value. This example gives B = 0.849972 m and S = 2.952939 rad.

The `continuous_bound` entry reports the geometry and angular factors,
interpolation allowance, floating-point guard and lower height. The
selector accepts `bounded_clear`, rejects an observed `sampled_violation`,
and withholds selection on `inconclusive` or `unassessed`. An inconclusive
bound can tighten when the interval count increases. On this same move,
14 intervals give a lower height of 4.8652 mm (inconclusive), while 15
intervals give 5.4723 mm and clear the threshold. The calculation
uses binary64 FK with a scale-dependent roundoff guard and inward
rounding of the final height. It is an engineering bound for the rigid
six-revolute-joint model. Formal interval arithmetic, manufacturing
variation in the outer envelope, elastic deflection, tracking error and
hardware beyond the declared boxes are outside its scope.

#### Include bounded joint tracking error in floor clearance

To the 200-interval extended-to-folded check above, append
`--layout-tracking-error-rad .001 .001 .001 .001 .001 .001`.
Each entry bounds the absolute difference between actual and commanded
joint angle throughout the move, in J1 through J6 order. The figures
below are illustrative tracking specifications for the 86 × 48 × 4.5 mm
forearm. Real tracking envelopes require measurements or drive specifications.

| Assumed error at each axis | Height-loss allowance | Lower height including tracking | Outcome at the 5 mm requirement |
| ---: | ---: | ---: | --- |
| 0 mrad | 0 mm | 9.5471 mm | Bounded clear |
| 1 mrad | 1.8833 mm | 7.6638 mm | Bounded clear |
| 3 mrad | 5.6499 mm | 3.8972 mm | Inconclusive |

The 3 mrad case leaves the nominal move bounded clear. The tracking
bound falls below the requirement, so the selector withholds the stock.
No floor penetration was observed. At 1 mrad, the shoulder accounts for
0.6933 mm of the allowance. The base yaw axis is parallel to world
vertical and contributes zero vertical movement.

For each joint the calculation bounds the largest corner displacement
by the chord `2 R sin(min(e, π)/2)`, using the absolute error bound e
and a configuration-independent downstream radius R. Descendant radii
use the lengths of the intervening translations and the terminal corner
offset. For a corner fixed to the joint's own child, the calculation
uses its perpendicular distance from the joint axis. Summing individual
chord bounds covers simultaneous errors of either sign, including
time-varying errors within those bounds. The allowance applies to
positions only. It does not qualify joint travel, drive loads or tracking
performance.

Read `tracking_allowance.by_joint` for the individual radii and allowances,
`continuous_bound` for the nominal segment, and `tracking_bound` for
the adjusted lower height. The startup profile selector uses the tracking
verdict when the six error bounds are supplied.

#### Size tracking specifications for all requested floor-clearance moves

For the 86 × 48 × 4.5 mm stock, use the 4 mm forearm extension and
replace the preceding move with `--layout-clearance-segment primary extended 200`.
Keep `--require-continuous-layout-clearance` and the six 0.001 rad error
limits. Add `--size-layout-tracking-error-scale`.

The full ±1 mrad request remains inconclusive on this move. The largest
common scale supported by the clearance calculation is
**0.9105837520582709**. The six forward-replay specifications are each
0.000910583752058271 rad. Their combined height-loss allowance is
1.714888335 mm, giving a lower height of **5.000000 mm**. This boundary
has zero modeled headroom. Replacing all six original error limits with
these replay values passes the 5 mm screen.

Read `geometry.inter_pose_floor.tracking_scale_sizing` for the factor,
the six error limits and the segment or tied segments with the lowest
nominal bound. Sizing intersects all requested moves for the same
layout, profile and length. It searches binary64 scale factors from 0
through 1, rounds the six scaled error limits outward, and replays the
same chord and height calculations used in the forward check. A full
pass returns 1, including when all specified errors are zero. An
unassessed move, nominal sampled violation, or insufficient nominal
continuous bound supplies no supported scale. Stock qualification
continues to use the originally requested errors.

#### Tighten a selected drive's tracking specification

For the same primary-to-extended move at 200 intervals, start with
±1 mrad on each axis and append `--scale-layout-tracking-joints j2_shoulder`.
The other five specifications remain at ±1 mrad. Their combined
height-loss allowance is 1.189987 mm, leaving 0.524901 mm for the
shoulder. The largest modeled shoulder scale is **0.7571083101569178**.
Replaying the resulting limits with the following argument selects the
86 × 48 × 4.5 mm stock at a lower height of exactly 5.000000 mm,
with zero additional headroom.

```sh
--layout-tracking-error-rad .001 .0007571083101569179 .001 .001 .001 .001
```

Selecting only `j6_tool_roll` gives `fixed_allowance_exceeds_budget`.
Even with zero roll error, the other five allowances yield a lower
height of 4.940236 mm, 0.059764 mm below the requirement. This result
limits what the conservative calculation supports. To size two drives
together, use `--scale-layout-tracking-joints j2_shoulder j3_elbow`.
The solver preserves the ratio of their requested tolerances. The original stock
verdict continues to use all six full errors. The sizing report records
the fixed and adjustable joints, the fixed-only lower height, the
limiting segments and, when feasible, six explicit replay values.

#### Check joint travel under the full tracking errors

For the 86 × 48 × 4.5 mm extended-to-folded example, add
`--check-layout-tracking-travel` with the six 0.001 rad error limits.
The elbow is closest to a stop at the folded endpoint. Its command
is −1.616804 rad. The worst negative error gives −1.617804 rad
against a −3.14 rad stop. At least **1.522196 rad** of joint travel
remains throughout this joint-linear move. Both the travel and the
tracking-aware floor checks pass.

To isolate the checks, give base yaw a deliberately oversized 3.15 rad
error while retaining 0.001 rad for the other five axes. The floor bound
still passes because base yaw leaves height unchanged. At the folded
endpoint the allowed negative yaw error would demand −3.15 rad,
exceeding the lower stop by 0.01 rad. The selector rejects this case.
This is a counterexample inside the assumed error envelope. It does not
represent a measured tracking excursion.

Read `geometry.tracking_joint_travel.by_joint` for each joint's closest
limit and `counterexample` for the largest overtravel when present.
For a joint-linear command, each coordinate reaches its extrema at an
endpoint. Adding and subtracting its absolute error bound checks the
whole segment, independent of the floor sample count. Equality passes.
Missing endpoints leave travel unassessed unless an available endpoint
already establishes a violation. The travel gate always uses the six
original error limits. The optional floor-only inverse sizing report
covers floor clearance. Replay a proposed error vector to check both
requirements. Travel can also be requested with sampled floor screening.

#### Sample separation between selected link envelopes

For the 86 × 48 × 4.5 mm profile, append the following options to the
200-interval extended-to-folded comparison.

```sh
--layout-interference-pair upper_arm tool_flange \
--layout-interference-pair forearm wrist_pitch_body
```

At each of the 201 joint configurations the check places the two stock
boxes using forward kinematics and tests their separating axes. For each
pair, the reported margin is the largest signed gap on a tested unit
axis. A positive gap establishes separation and lower-bounds the
Euclidean distance between boxes. The smallest such margin over the
samples was 248.642 mm for upper arm versus tool flange at 172/200 and
64.601 mm for forearm versus wrist pitch body at the folded endpoint.
Both pairs pass. The unchanged-length group is unassessed because
its extended endpoint was unavailable.

Read `geometry.sampled_self_interference.minimum_by_pair` for the
segment, fraction, signed margin, world axis and joint coordinates.
The test uses face axes and edge-cross-edge axes. An overlapping pair,
unresolved contact, or a missing endpoint prevents selection when this
check is requested. Numerical near-contact and potentially decisive
near-parallel axes are treated as unresolved if separation cannot be shown.

These are rectangular outer envelopes. Their overlap can overstate
contact for hollow sections or shaped hardware. Only the named
nonadjacent pairs and nominal joint samples are covered. Continuous
self-clearance, tracking-error effects on the two moving bodies and
the geometry of unmodeled fasteners, cables and attachments require
separate checks.

#### Bound link separation continuously along a nominal move

Append `--require-continuous-layout-separation` to the preceding
two-pair, 200-interval extended-to-folded study. The selected
86 × 48 × 4.5 mm forearm and 4 mm extension give the following lower
bounds throughout this rigid, joint-linear move.

| Link pair | Minimum sampled projection gap (mm) | Maximum relative movement to nearest sample (mm) | Continuous lower distance (mm) |
| --- | ---: | ---: | ---: |
| Upper arm / tool flange | 248.642 | 1.841 | 246.801 |
| Forearm / wrist pitch body | 64.601 | 0.159 | 64.442 |

Express both boxes in the proximal link frame. All joint motions up to
and including that link cancel from their relative transform. At any
progress value the nearest grid point is at most half an interval away.
For each remaining joint between the boxes, bound the movement of any
distal-box point by the chord for that angle change and its downstream
radius. Summing those bounds limits the loss of separation along the
sample's separating axis. Subtracting the movement allowance and the
floating-point guards from the sample gaps bounds the Euclidean box
distance from below. Different samples may use different axes.

Read `geometry.sampled_self_interference.continuous_separation` for the
governing pair, segment, sample, per-joint chord bounds and signed
margin. A strictly positive bound qualifies the pair. A coarse grid
can leave a move inconclusive with all sampled boxes clear. A sampled
overlap has a separate witness. Missing endpoint solutions prevent
qualification. This bound covers the named outer envelopes at nominal
joint angles. The separately configured tracking allowances for floor
and travel checks do not enter the link-separation calculation.

#### Include joint tracking error in link separation

For the extended-to-folded move on the 86 × 48 × 4.5 mm stock, specify
200 intervals and replace the link pairs with the following arguments.

```sh
--layout-interference-pair base_column forearm \
--layout-tracking-error-rad .001 .00075 .001 .001 .001 .001 \
--require-tracking-layout-separation
```

The smallest sampled projection gap is 41.180363 mm at the extended
endpoint. Including motion between samples gives a nominal lower distance
of 39.874657 mm. Shoulder tracking error of ±0.75 mrad contributes a
0.277133 mm displacement allowance. Elbow error of ±1 mrad adds
0.174832 mm. The resulting continuous lower distance between the two
stock envelopes is **39.422693 mm**.

In the base-column frame, base yaw cancels and the three wrist axes
cannot move the forearm. For each remaining joint, the radius bound
from the nominal separation calculation also bounds the displacement
from its tracking error. The sum of the error chords applies at every
progress value. Subtracting it from the nominal bound covers simultaneous
errors of either sign anywhere in the move.

Read `tracking_separation` next to `continuous_separation` under
`geometry.sampled_self_interference`. The tracking gate requires a
strictly positive robust separation bound for every requested pair and
segment. A nonpositive bound without a sampled overlap is inconclusive.
The gate uses the full six supplied error limits. Elastic deformation,
stock outer-dimension tolerances, attachments and unlisted pairs are
outside this link-envelope calculation.

#### Specify a minimum distance between link envelopes

Add `--minimum-layout-separation-m .039` to the preceding tracking-aware
base-column / forearm check. With 200 intervals on extended-to-folded,
the 86 × 48 × 4.5 mm forearm has a continuous lower distance of
42.870206 mm under the specified errors. With an explicit positive
distance requirement the checker also projects both boxes on the
direction joining a feasible pair of nearby points at each sample.
At extension, this raises the projection gap from 41.180363 mm to
44.627876 mm. After accounting for relative motion between samples,
the nominal lower distance is 43.322170 mm. Joint tracking allowances
reduce it by a further 0.451964 mm.

| Required distance | Lower-bound headroom | Outcome |
| ---: | ---: | --- |
| 39 mm | +3.870206 mm | Selected |
| 42 mm | +0.870206 mm | Selected |
| 43 mm | −0.129794 mm | Nominal move passes, tracking-aware result inconclusive |
| 45 mm | −2.129794 mm | Shortfall witnessed at the extended endpoint |

A lower bound below the target does not establish a violation. For
the 45 mm target the checker found one point in each stock box only
44.627876 mm apart, confirming a shortfall of at least 0.372124 mm.
The two coordinates in the unlifted arm base frame are (150, 45, −24)
and (178.364853, 79.454062, −24) mm. The common vertical mount lift
preserves their distance. An error of zero on every axis is admitted
by the tracking specification, so this nominal sample is also a valid
counterexample to the tracking-aware requirement.

The checker tests box vertices against feasible clamped points in the
opposite box. Their distance supplies an upper bound. Projecting the
complete boxes onto the line joining the two points independently
supplies a lower bound. The direction need not be optimal. The checker
retains the strongest guarded lower bound from the support direction
and the separating axes. The limiting sample records the chosen axis
and its source. Neither operation requires finding the closest points
between skew edges. Read `requirement_headroom_m`
for the signed lower-bound margin and `sampled_shortfall_witness` for
an observed pair and its guarded upper distance. Positive required
distances accept equality to the guarded lower bound. A zero-distance
requirement retains the strict non-contact gate.

#### Check a gripped workpiece against forearm stock

In the preceding profile study, replace the base-column pair with
`--layout-attachment-interference-pair workpiece forearm`. Use
`--minimum-layout-separation-m .156`, the same tracking bounds and 200
intervals on extended-to-folded. The offset-grip layout represents the
workpiece by an 80 mm cube centered at (10, 61, 0) mm in the tool frame.

| Workpiece to forearm, 86 × 48 × 4.5 mm stock | Distance (mm) |
| --- | ---: |
| Minimum sampled projection gap, at the folded endpoint | 157.574414 |
| Continuous lower distance at nominal joint angles | 157.097842 |
| Continuous lower distance under tracking errors | 156.408115 |

The 156 mm target has 0.408115 mm modeled headroom. A 157 mm target
leaves the tracking-aware result inconclusive. A 165 mm target fails
at a nominal sample where two feasible points are 157.574414 mm apart.
The three wrist
joints contribute 0.689728 mm of tracking allowance. Earlier joints
move the workpiece and forearm together. The calculation places the
workpiece using its declared box center and side lengths. Every corner
is transformed through the actual tool frame when bounding its relative
radius. The workpiece load center remains a separate dynamics input.

Attachment names refer to the boxes declared in each evaluated layout.
Results label the attachment as `attachment:workpiece` to distinguish it
from an arm link. The flange and a rigid attachment
share all six joints, so their relative geometry is constant.
The pair may also be used with sampled-only screening or nominal
continuous screening. The collision model uses the declared outer boxes.
Gripper compliance, object slip and uncertainty in the grasp pose
require additional data.

#### Include uncertainty in the grasp pose

In the offset-grip example, check the workpiece against the tool flange
on the extended-to-folded move and set a 4 mm required distance.

```sh
--layout-attachment-interference-pair workpiece tool_flange \
--minimum-layout-separation-m .004 \
--layout-grasp-uncertainty workpiece .00025 .005
```

The 80 mm cube's inner face is at tool-local Y = 21 mm and the 32 mm
flange's outer face is at Y = 16 mm. Their nominal gap is 5 mm.
The flange and workpiece share every joint, so joint tracking errors
do not reduce their relative separation. Grasp uncertainty acts on
the workpiece alone.

| Assumed center translation norm | Assumed angle about box center | Clearance lower bound | 4 mm requirement |
| ---: | ---: | ---: | --- |
| 0 mm | 0 rad | 5.000000 mm | Pass |
| 0.25 mm | 0.005 rad | 4.403590 mm | Pass |
| 0.50 mm | 0.010 rad | 3.807183 mm | Inconclusive |

An attachment corner can move by at most the translation norm plus
`2 R sin(min(angle, π)/2)`, where R is the box half-diagonal, measured
from its declared center. Here R = 69.282032 mm. This calculation
covers translations in any direction and rotations about any axis
through the center. It subtracts the allowance from the nominal
continuous distance, or from the tracking-aware distance when its
gate is enabled. The wider uncertainty in the table withholds the
stock because the calculation cannot establish the required clearance.

Repeat `--layout-grasp-uncertainty` for another checked attachment.
Read `grasp_separation` alongside the earlier results for the
per-pair displacement allowance and governing segment. These are
assumed bounds on grasp pose. They apply to the explicitly named
attachment-to-link separation checks. The mass centers, structural
loads, IK targets and floor-envelope calculations retain their own
input geometry.

#### Replay a grasp perturbation that falls short of the gap requirement

For the same 4 mm workpiece-to-flange requirement, run
`--layout-grasp-uncertainty workpiece .0005 .015`. A translation of
0.5 mm along negative tool Y and a +0.015 rad rotation about tool Z
through the declared cube center put these two points less than 4 mm
apart at the extended endpoint.

| Point | Tool X (mm) | Tool Y (mm) | Tool Z (mm) |
| --- | ---: | ---: | ---: |
| Midpoint of a workpiece edge after the perturbation | −29.395523 | 19.904522 | 0 |
| Point on the flange face | −29.395523 | 16.000000 | 0 |

Their distance is 3.904522 mm, establishing a shortfall of at least
0.095477 mm within the assumed grasp envelope. The nominal move and
joint-tracking checks continue to pass. With the same translation
limit and a 0.0075 rad rotation limit the result remains inconclusive.

When the positive distance requirement remains unresolved, the screen
tries zero rotation and both rotation signs about the three tool axes
at the limiting nominal sample for each affected segment and pair.
For each trial it projects box vertices, edge midpoints, face centers
and the box center onto the other box, then translates the attachment
toward a feasible link point within the center-translation limit. A
guarded point-distance upper bound below the requirement produces
`witnessed_grasp_shortfall`. The finite trials do not establish safety
when they find no violating pair.

Read `grasp_separation.grasp_shortfall_witness` for the joint pose,
signed rotation, translation vector, attachment point relative to its
box center and point in the link's original frame. These inputs replay
a permitted perturbation in the rigid-geometry model. Physical slip
requires separate measurement.

#### Rotation tolerance at a fixed grasp translation

Add `--size-layout-grasp-rotation` to the extended-to-folded example above
with `--minimum-layout-separation-m .004` and
`--layout-grasp-uncertainty workpiece .0005 .015`. For each attachment
the report gives the largest angle up to the requested angle whose
guarded clearance lower bound meets the specified gap across every
checked pair and segment. It keeps the full translation tolerance.
A box corner at radius `r` from its declared center can move by up
to `2 r sin(angle/2)` for angles up to π. This bounds rotations about
any axis through that center.

For the 80 mm cube the corner radius is 69.282032 mm. The limiting
pair is the workpiece and tool flange on the 200-interval segment.
Their lower bound before grasp perturbations is 5.000000 mm, leaving
0.500000 mm for the rotational displacement after allowing 0.5 mm
of translation and reserving the 4 mm gap. The reported rotation is
0.0072168940256246575 rad. Replacing `.015` by that value in the
forward command selects the profile with a 4.000000 mm clearance
bound. At the original 15 mrad input the observed shortfall still
rejects it. Keep fewer digits by rounding the angle downward when
specifying a fixture tolerance.

Read `grasp_rotation_sizing.workpiece` under `sampled_self_interference`
for the limiting segment, pair and replayed bound. A fixed translation
of 1.1 mm leaves a 3.900000 mm lower bound at zero rotation and
returns `fixed_translation_exceeds_budget`. A missing requested segment leaves the tolerance unassessed.
The reported angular allowance applies to the rigid enclosure model.

#### Translation tolerance at a fixed grasp rotation

For the same 80 mm cube and 4 mm flange clearance, replace the two
grasp options in the preceding command with
`--layout-grasp-uncertainty workpiece .0005 .01 --size-layout-grasp-translation`.
At a fixed 10 mrad rotation tolerance the guarded distance is
4.307183 mm before translation. The maximum supported center translation
is 0.0003071825636532726 m across the extended-to-folded segment.
Replaying this value in place of `.0005` gives a 4.000000 mm lower bound.
A fixture specification of 0.30 mm rounds inward and leaves about 7 µm
of modeled clearance above the requirement.

At 15 mrad the rotation allowance alone consumes the budget and the
result is `fixed_rotation_exceeds_budget`. Read
`grasp_translation_sizing.workpiece` for the limiting pair, segment,
signed headroom and replay. Both sizing flags can be used together.
Each calculation holds the other **original** tolerance fixed. To test
a new pair of tolerances, enter them together in the forward command.

#### Proportional translation and rotation tolerances

When the fixture design permits reducing both tolerances in the same
proportion, use
`--layout-grasp-uncertainty workpiece .0005 .015 --size-layout-grasp-scale`
in the preceding 4 mm clearance study. For scale `s`, center
translation contributes `s × 0.5 mm` and rotation contributes a
corner displacement of `2r sin(s × 0.015 / 2)`, where the cube's
corner radius `r` is 69.282032 mm. The solver evaluates the angular
chord at each trial scale and replays the resulting pair of tolerances
through the guarded clearance calculation.

For the 200-interval extended-to-folded segment the largest supported
scale is **0.649677018223777**. The workpiece-to-flange pair governs.
Replaying `--layout-grasp-uncertainty workpiece .0003248385091118885 .009745155273356655`
gives a 4.000000 mm lower bound. Specifying a scale of 0.64 instead
would allow 0.32 mm center translation and 9.6 mrad rotation, with
about 15 µm of modeled clearance above the requirement.

Each attachment receives its own scale in `grasp_scale_sizing` across
all its requested pairs and segments. Stock selection uses the original
input tolerances. A missing segment leaves the scale unassessed. A
clearance failure at zero grasp error prevents a supported scale.

#### A grasp pivot away from the workpiece center

The preceding studies assume rotation about the center of the box.
If the fixture rotates the part about a pin or wrist datum, add
`--layout-grasp-pivot-m workpiece X Y Z` to the same command. Coordinates
are metres in the nominal tool frame. Each pivot applies to one named
attachment with a declared grasp uncertainty. Rotation about this point
can itself move the box center. The translation allowance bounds the
additional rigid shift after rotation.

Using the preceding 0.5 mm, 15 mrad workpiece specification and
`--size-layout-grasp-scale` gives the following results for a 4 mm gap.

| Pivot in tool coordinates (m) | Farthest corner (mm) | Supported scale | Result at full requested tolerances |
| --- | ---: | ---: | --- |
| Box center (0.01, 0.061, 0) | 69.282 | 0.649677 | Witnessed gap at most 3.904523 mm |
| Tool origin (0, 0, 0) | 119.587 | 0.435958 | Inconclusive |
| Offset pivot (0.12, 0.061, 0) | 160.312 | 0.344272 | Witnessed gap at most 2.254585 mm |

For the offset-pivot row, append `--layout-grasp-pivot-m workpiece .12 .061 0`.
The reported allowances are 0.172135986 mm translation and 5.164079575 mrad
rotation (rounded). Replay the full-precision JSON values when testing the
boundary. The solver bounds angular displacement using the farthest corner
from the specified pivot. To replay a shortfall witness, reconstruct the
nominal tool-frame point from the box center and local point, subtract the
pivot, apply the reported rotation, then add the pivot and translation.
The pivot changes grasp error kinematics only. Mass, center of mass and
nominal recovered poses keep their input values.

#### Rotation constrained to a fixture pin

For a part whose rotation error is constrained by a pin, specify the pin
direction in tool coordinates as well as a point on its centerline.
For the offset fixture above, append
`--layout-grasp-axis workpiece 1 0 0 --layout-grasp-pivot-m workpiece .12 .061 0`
to the proportional sizing command (specify the pivot once). The axis is
dimensionless and its sign is arbitrary. The input angle is the maximum
absolute deviation in either direction. Translation remains bounded in
all directions.

For each box corner the solver computes its perpendicular distance from
the pin centerline. The largest such distance sets the rotation chord
bound used in the forward clearance check and all three inverse tolerance
calculations. Shortfall witnesses use signed rotations about the specified
axis. An unresolved result means that the clearance bound missed the
requirement and the tested admissible poses produced no violating point
pair. The axis model assumes the fixture constrains rotation to this
line throughout the segment.

| Pin axis through (0.12, 0.061, 0) m | Perpendicular radius (mm) | Supported scale | Full 0.5 mm and 15 mrad request |
| --- | ---: | ---: | --- |
| Tool X | 56.569 | 0.741552 | Inconclusive |
| Tool Y | 155.242 | 1.000000 | Bounded clearance of 4.500000 mm |
| Tool Z | 155.242 | 0.353529 | Witnessed gap at most 2.254585 mm |

Y and Z give the same radius for this cube but produce different point
trajectories relative to the flange. The X-axis result permits
0.370775817 mm translation together with 11.123274510 mrad rotation
(rounded). Replay the full-precision tolerances from the JSON report.

#### Clearance along a fixture pin

Run the preceding offset-pivot study with
`--layout-grasp-axis workpiece 0 1 0 --size-layout-grasp-scale`
and `--layout-grasp-uncertainty workpiece .0005 .015`.
The pin projection gives an independent lower bound when the two boxes
share a rigid frame. Rotation about the pin preserves the axial coordinate
of every point. In tool Y the nominal workpiece starts at 21 mm and the
flange ends at 16 mm. Their 5 mm interval gap leaves 4.5 mm after a
0.5 mm translation in any direction, including translation toward the
flange. This exceeds the required 4 mm throughout the extended-to-folded
segment. The original tolerances pass together at scale 1.0.

The result records the guarded nominal projection in
`pin_projection_gap_m` and the translated signed bound in
`pin_projection_after_translation_m`. The calculation applies only
to an attachment paired with the terminal link and no intervening joints.
For another link the changing relative pose requires the existing joint
motion and rotation chord bounds. Each sizing trial evaluates the
stronger bound available for each pair and segment before identifying
the governing case.

#### Pin installation angle for arbitrary workpiece rotation

Add `--size-layout-grasp-axis-cone` to the Y-pin clearance example
above. This diagnostic sizes an installation tolerance on the direction
of the pin. The workpiece may spin through any angle about the actual
pin while the independent translation remains bounded by 0.5 mm.

For the 4 mm requirement, the 86 × 48 mm forearm study supports a cone
half-angle of **0.003520719380128426 rad** (about 0.202°) around tool Y.
At zero inclination, the two intervals along the pin have a nominal
gap of 5 mm. The governing difference of box vertices has axial
component 5 mm and transverse component 142.007922 mm. For cone
half-angle β, this corner gives a gap of
`5 cos(β) − 142.007922 sin(β) − 0.5` mm. The guarded result at the
reported boundary is 4.000000 mm.

The solver checks the eight corners of the box containing all
workpiece-minus-flange point differences. For each admissible pin
direction, spin about that line preserves projection onto the line,
independently of the pivot location. Read the limiting corner and
replayed gap in `grasp_axis_cone_sizing.workpiece`. The result applies
to separation from the rigid terminal link. Other links retain their
existing checks at the specified nominal axis. An installation error
larger than this cone needs another clearance analysis.

#### Locating tolerances at two pin stations

A drawing can specify radial position tolerances at two stations along
the pin. For the Y-pin example, add
`--layout-grasp-pin-stations-m workpiece .1 .00015 .00020`.
The first value is the fixed axial spacing in metres. The next two are
the radii of independent circular tolerance zones in parallel planes
normal to the nominal pin. Each nominal station center lies on the pin
axis. The command computes the cone diagnostic automatically.

Opposite transverse errors attain the maximum tilt
`atan2(radius_A + radius_B, axial_span)`. With a 100 mm span and
radii of 0.15 and 0.20 mm, that tilt is about 0.200534° and meets the
0.201722° cone. Increasing the second radius to 0.21 mm gives about
0.206264°, exceeding the supported cone. For equal radii the limiting
radius is half the span times the tangent of the allowable angle.
The guarded equal radius in this case is 0.176036696 mm, corresponding
to a diametric zone of 0.352073393 mm (rounded).
Read `grasp_axis_cone_sizing.workpiece.pin_stations` for the guarded
equal radius, its diametric tolerance zone and the verdict for the
specified pair. Stock selection continues to use nominal-axis inputs.

Only the direction of the line joining the station centers enters
this check. Moving the pivot of a rotation preserves projection onto
the actual pin direction. Any separate shift of the installed workpiece
relative to the flange must be included in the independent translation
allowance already supplied. This model assumes fixed axial spacing and
a straight rigid pin.

#### Minimum spacing for specified station radii

The same `--layout-grasp-pin-stations-m` command also sizes the axial
spacing for the two supplied radial tolerances. With nonzero radii and
a positive allowable tilt, the ideal minimum is the sum of the radii
divided by the tangent of the allowable tilt. The report gives the
smallest positive binary64 span that passes the guarded forward check.

| Station radii (mm) | Specified span (mm) | Minimum span (mm) | Specified minus minimum (mm) |
| --- | ---: | ---: | ---: |
| 0.15 and 0.20 | 100 | 99.411091 | +0.588909 |
| 0.15 and 0.21 | 100 | 102.251408 | −2.251408 |

For the second row, change the argument to
`--layout-grasp-pin-stations-m workpiece .102252 .00015 .00021`
to replay a passing span rounded upward to 102.252 mm.
The fields `minimum_axial_span_m`, `span_margin_m` and
`minimum_span_replay_upper_rad` report the boundary and its replay.
Any positive axial span suffices when both radii are zero. In that
case the mathematical infimum is zero and the report leaves the
minimum empty. With a zero allowable tilt and a positive radius,
no finite span meets the tilt requirement.

#### Manufacturing tolerance on station spacing

For stations specified at 102.252 mm nominal with a ±0.010 mm axial
spacing tolerance, use the two arguments below in the preceding Y-pin
clearance example.

```sh
--layout-grasp-pin-stations-m workpiece .102252 .00015 .00021 \
--layout-grasp-pin-span-tolerance-m workpiece .000010
```

The 0.15 mm and 0.21 mm radial tolerances require at least
102.251408 mm of actual spacing. The nominal passes, but its shortest
permitted spacing is 102.242 mm, about 9.408 µm below the requirement.
The minimum nominal spacing with this manufacturing tolerance is
102.261408 mm (rounded). Replaying 102.262 mm nominal gives 102.252 mm
at the short endpoint and approximately 0.592 µm of spacing margin.

The tilt decreases as the axial spacing increases, so checking the
shortest spacing covers the whole specified interval. The
`manufacturing_span` record contains that endpoint, its angular verdict,
the supported minimum nominal and the signed nominal spacing margin.
The calculation rounds the shortest manufactured span down and the
required nominal span up whenever the exact addition or subtraction
falls between representable values. A tolerance that permits zero
spacing fails the two-station model. The input describes tolerance on
the distance between stations, with the two independent radial
tolerances specified separately.

#### Require qualified pin stations during stock selection

Append `--require-layout-grasp-pin-stations` to the preceding 86 × 48 mm
profile comparison to use the station inspection limits as acceptance
criteria. All declared station pairs must pass for the stock candidate.
For each pair, the selector uses its shortest manufactured span when a
spacing tolerance was supplied and its specified fixed span otherwise.
A missing terminal-link assessment also disqualifies the candidate.

For the Y-pin layout and 4 mm gap, use these arguments with the
preceding study.

```sh
--layout-grasp-pin-stations-m workpiece .102252 .00015 .00021 \
--layout-grasp-pin-span-tolerance-m workpiece .000010 \
--require-layout-grasp-pin-stations
```

At 102.252 mm nominal the short endpoint exceeds the supported cone.
The profile group returns `no_match`, with a `pin_station_clearance`
rejection for the workpiece. Replacing `.102252` with `.102262` restores
selection of the 86 × 48 × 4.5 mm forearm for the +4 mm length design.
The candidate records the basis, angular demand and allowable angle
under `geometry.pin_station_qualification.attachments.workpiece`.
Omitting the requirement flag keeps the station results diagnostic.

#### Clearance at the installed station angle

The same pin-station CLI reports the projected gap at the worst tilt
admitted by the two radial tolerance zones. The shortest manufactured
span has its own evaluation. For the preceding 4 mm gap requirement,
0.15 and 0.21 mm radial tolerances and ±0.010 mm spacing tolerance,
the table gives the guarded results.

| Nominal span (mm) | Nominal gap (mm) | Short-end gap (mm) | Short-end headroom (nm) | Selection |
| ---: | ---: | ---: | ---: | --- |
| 102.252 | 4.000002897 | 3.999953991 | −46.009 | No match |
| 102.262 | 4.000051793 | 4.000002897 | +2.897 | Selected |

Read `signed_projected_gap_lower_m`, `clearance_lower_m` and
`clearance_headroom_m` in `pin_stations` and its `manufacturing_span`
record. The projected gap includes the independent translation allowance
and permits arbitrary spin about the installed axis. Overlapping
projections give a zero physical distance lower bound. A negative
headroom is the resulting shortfall against the specified distance.
Missing geometry or a nonpositive manufactured spacing leaves the
corresponding clearance fields empty. The nanometre differences above
are margins of the rigid geometry calculation.

#### Require a clearance reserve at the pin stations

In the preceding study, add
`--layout-grasp-pin-clearance-reserve-m workpiece .000001` to require
an additional 1 µm above the 4 mm gap for the workpiece. The
`--require-layout-grasp-pin-stations` flag applies this stricter
requirement to stock selection. Without that flag the reserve calculation
is diagnostic. Each attachment can have its own reserve.

The baseline cone and station report still use the original 4 mm gap.
The nested `pin_stations.clearance_reserve` record sizes the cone,
station tolerances and minimum nominal span for a 4.001 mm requirement.
When a spacing tolerance is specified, read its `manufacturing_span`
record for both the minimum nominal spacing and the clearance headroom
remaining after reserving the extra gap.

For 0.15 and 0.21 mm radial tolerances and ±0.010 mm spacing tolerance,
the reserve increases the minimum nominal spacing from 102.261408 mm
to 102.466310 mm (rounded). At 102.262 mm nominal, the baseline
short-end gap passes, but reserve-adjusted headroom is −0.997103 µm
and the gated run returns `no_match`. Change the station span to
`.1025` m and replay. The 86 × 48 × 4.5 mm profile is selected with
+0.164036 µm remaining above the reserved gap at the short endpoint.

#### Change one station tolerance at fixed spacing

When the housing fixes the pin spacing, the same station command reports
how much one radial tolerance can change while retaining the other.
Read `individual_radius_sizing.a` or `.b` under the fixed-span report,
its `manufacturing_span`, or the corresponding reserve-adjusted record.
Each entry gives the opposite radius held fixed, the largest supported
adjustable radius and its signed margin relative to the drawing.

For 102.262 ± 0.010 mm spacing with station A held at 0.15 mm, the
maximum B radius changes as follows.

| Required gap | B maximum at nominal span (mm) | B maximum at shortest span (mm) |
| --- | ---: | ---: |
| 4.000 mm | 0.210037293 | 0.210002086 |
| 4.001 mm | 0.209317254 | 0.209282117 |

With the 1 µm reserve active, tighten B from 0.210 mm to 0.209 mm
and retain the fixed spacing. In the preceding gated command use
`--layout-grasp-pin-stations-m workpiece .102262 .00015 .000209`.
To keep B at its original 0.210 mm instead, the short-end limit for
A is 0.149282117 mm (rounded). Each inverse result assumes the
opposite station's original input radius. If that fixed radius alone
exceeds the cone, the adjustable side has no supported radius,
including zero.

#### Tighten both pin station tolerances proportionally

At the same 102.262 ± 0.010 mm spacing, suppose the fixture drawing
retains the 5:7 ratio between the A and B radii. The preceding station
command reports the largest common multiplier between zero and one
that meets the station angle allowance. Read `proportional_radius_sizing`
in each station result. The two scaled radii and the replayed upper
angle accompany the scale. This diagnostic leaves the supplied radii
in force for stock selection.

| Required gap | Scale at nominal spacing | Scale at shortest spacing |
| --- | ---: | ---: |
| 4.000 mm | 1.000000000 | 1.000000000 |
| 4.001 mm | 0.998103483 | 0.998005881 |

With the 1 µm reserve active, the short endpoint requires a reduction
of about 0.1994% in both radii. Replay the reported pair in the gated
command using
`--layout-grasp-pin-stations-m workpiece .102262 .0001497008820775171 .00020958123490852397`.
The physical spacing and its manufacturing tolerance stay fixed. For a
production drawing, round the radii inward if fewer digits are available.

#### Round station radii to a drawing increment

For the same 102.262 ± 0.010 mm fixture, add
`--layout-grasp-pin-radius-increment-m workpiece .000001` to use a
1 µm radius increment on the drawing. Each recommended radius rounds
down independently from the proportional solution to a whole number of
decimal increments. After rounding, the A:B ratio can change slightly.
The report evaluates the resulting pair at the applicable installed
spacing and clearance requirement.

For the 1 µm clearance reserve at the short endpoint, the proportional
solution gives 0.149700882 mm and 0.209581235 mm. The drawing therefore
specifies **0.149 mm and 0.209 mm**. Read
`clearance_reserve.manufacturing_span.drawing_radii` for the tick counts,
replayed upper angle, physical clearance lower bound and remaining
headroom. To apply the recommendation, rerun the gated command with
`--layout-grasp-pin-stations-m workpiece .102262 .000149 .000209`.
The original drawing proposal remains in force until its station inputs
are changed. At 102.252 mm actual spacing, the rounded drawing gives
a guarded tilt of 0.003501140 rad and a 4.002780795 mm lower gap,
leaving 1.780795 µm above the reserved 4.001 mm requirement.

On a 0.2 mm increment the same A radius rounds to zero. A
`rounded_to_zero` result identifies the affected station and marks the
proposal unusable, even if its numerical clearance passes. An input
radius intentionally specified as zero remains zero.

#### Revise only one station on the drawing

If one locating bore is already machined, use the same drawing increment
and inspect `drawing_radii.one_sided.a` or `.b`. The key identifies the
station the drafter can revise. The calculation holds the opposite input
radius fixed, even when it lies between drawing increments. It limits
the adjustable radius to the smaller of its current drawing value and
its computed allowance before rounding down. A null tick count denotes
the station that was held fixed.

For the 1 µm drawing increment, 1 µm clearance reserve and
102.262 ± 0.010 mm spacing, either short-end alternative meets the requirement.

| Adjustable station | Drawing radius A (mm) | Drawing radius B (mm) |
| --- | ---: | ---: |
| A | 0.149 | 0.210 |
| B | 0.150 | 0.209 |

The two pairs have the same sum of radial tolerances. At the shortest
span, both yield a 4.001391846 mm lower gap and +0.391846 µm of
clearance above the 4.001 mm requirement.

Read each option's guarded tilt, clearance and signed headroom before
substituting the pair in the station command. If the fixed station
alone exhausts the cone, `fixed_only_replay` shows the result with a
zero adjustable radius. A positive radius that would round to zero has
status `rounded_to_zero` and is marked unusable. Stock selection uses
the supplied radii until the drawing is explicitly revised.

#### Qualify stock against an explicitly revised drawing

Add `--apply-layout-grasp-pin-drawing workpiece a-only` to the preceding
1 µm increment example to select stock with the rounded A radius and
the original B radius. Use `b-only` to revise B alone or `both` to
apply the two radii from the proportional drawing. Each attachment
requires its own explicit strategy and drawing increment. Supplying
a strategy enables pin-station qualification. Other declared station
pairs continue to use their original drawing inputs.

The 102.262 ± 0.010 mm study below uses the workpiece's 1 µm clearance
reserve and the shortest manufactured span. The original 0.150 and
0.210 mm radii fail the 4.001 mm requirement. Each explicit alternative
qualifies the 86 × 48 × 4.5 mm profile.

| Strategy | Applied A radius (mm) | Applied B radius (mm) | Headroom above 4.001 mm (µm) |
| --- | ---: | ---: | ---: |
| a-only | 0.149 | 0.210 | +0.391846 |
| b-only | 0.150 | 0.209 | +0.391846 |
| both | 0.149 | 0.209 | +1.780795 |

Read `selected.applied_pin_drawings` for the dimensions associated
with the chosen stock, and `geometry.pin_station_qualification` for
the original verdict and the replay used in selection. A missing or
unusable drawing leaves the candidate ineligible. Without the apply
option, rounded radii remain recommendations.

#### Export a selected design for review

Append `--export-layout-selection-csv selected-arm.csv` to the preceding
profile comparison with `--apply-layout-grasp-pin-drawing workpiece a-only`.
The command writes a UTF-8 CSV at a new path and prints the detailed JSON
report to standard output. It publishes the CSV only after all rows have
been written. An existing destination raises an error.

Each layout and forearm length change has one row per selected station
drawing or qualified station. A design without station checks has one
stock row. A group with no matching stock or incomplete requirements
gets a status row with empty selection fields and the names of unmet
checks. Geometry and mass refer to nominal stock. Peak forearm root
stress and TCP bending refer to the governing zero-speed startup case,
with separate pose and wall witnesses for each quantity. Joint rating
demand is in N·m, root stress in Pa and bending displacement in metres.
The signed station clearance headroom belongs to that station's
qualification basis. A diagnostic basis is labelled separately.

For the offset-grip A-only study, the CSV contains a no-match row for
the unchanged forearm length and a selected row for the 4 mm extension.
The latter gives 86 × 48 × 4.5 mm stock, a nominal forearm mass of
0.509020096 kg and applied radial tolerances of 0.149 and 0.210 mm.
The governing 4.3 mm wall at the extended pose reaches 5.143280 MPa
root stress and 0.366018 mm TCP bending. Clearance headroom at the
short station spacing is 0.391846 µm above the reserved requirement.
Potential spreadsheet formulas in text labels are escaped with a
leading apostrophe. The JSON retains the original labels.

#### Compare all candidate sections

For the same profile comparison, request a second file to inspect the
alternatives behind the choice. Supply two distinct new output paths.

```sh
--export-layout-selection-csv selected-arm.csv \
--export-layout-candidates-csv all-candidates.csv
```

The candidate export also works on its own. The group-level `status`
describes the layout and length. Read `candidate_status` for each
individual section. A selected group can include a rejected section
and an eligible heavier alternative. A section checked against
multiple attachments has a separate row for each station decision.
Count distinct sections before comparing masses.

Signed margins are limit minus demand. Negative bending headroom
means the modeled displacement exceeded its limit. Empty fields
indicate unavailable evidence. Read `unmet_checks` and the JSON list
in `rejection_details` alongside the margins, because an invalid
pose can exclude a candidate even when the assessed loads pass.

In the [six-row example](../../docs/physical_ai/offset-grip-candidates.csv)
the 82 × 43 × 5 mm section at +4 mm length has 1.555 MPa of stress
margin but misses the bending target by 7.130 µm. The two passing
alternatives are visible beside it. The existing selection-only CSV
retains its original columns.

#### Compare passing stock on mass, stress and bending

Add `--layout-stock-pareto` to the preceding candidate comparison.
The three quantities minimized within each layout and length group are
nominal forearm mass, peak forearm root normal stress under startup
loads, and peak working-point bending displacement. Only passing
stock with all three finite, nonnegative measures participates.

A stock is dominated when another passing candidate is equal or
better on every measure and strictly better on at least one. Equal
objective triples remain tied. The JSON records a nondominated witness
stock for every dominated row. The existing mass-based selection rule
continues to choose the stock. Add
`--export-layout-candidates-csv pareto-stock.csv` to include
`pareto_status`, unassessed metric names, and the witness section
dimensions in the catalog CSV.

In the three-section +4 mm study, the selected 86 × 48 × 4.5 mm section
has mass 0.509020 kg, stress 5.143280 MPa and TCP bending 0.366018 mm.
The 76 × 43 × 7.2 mm alternative weighs 0.681517 kg and bends
0.369180 mm, but reaches a lower stress of 4.652849 MPa. Both are
nondominated. The 82 × 43 × 5 mm option exceeds the bending limit
and is excluded before comparison.

#### Select a forearm for an 82 × 43 mm envelope

Append `--layout-stock-envelope-m .082 .043 --layout-stock-pareto`
to the three-section startup profile study. Use
`--export-layout-candidates-csv envelope-stock.csv` to export its
dimensional margins. The first dimension limits nominal outer height
and the second limits nominal outer width in the installed section
orientation. Matching a limit exactly passes. Height and width are
checked independently, so rotating a section in its mount would require
a separate design study.

In the +4 mm group, the 86 × 48 × 4.5 mm section exceeds the available
height by 4 mm and width by 5 mm. The 82 × 43 × 5 mm section fits exactly
but exceeds its startup bending limit by 7.130 µm. The selected section
is therefore **76 × 43 × 7.2 mm**, with 6 mm of height headroom and zero
width headroom. Its nominal forearm mass is 0.681517 kg. It is the
only passing section admitted to the Pareto comparison in this group.

Read each candidate's `stock_envelope` for both signed margins.
Oversized candidates retain their structural and station evidence.
The check uses nominal outside dimensions. Fabrication variation in
those dimensions, fastener protrusions and motion clearance require
separate checks.

#### Allow for stock oversize and assembly clearance

For maximum positive deviations of 0.2 mm in each outside dimension
and a total assembly clearance of 0.3 mm on each axis, append
`--layout-stock-oversize-m .0002 .0002 --layout-stock-clearance-reserve-m .0003 .0003`
to the three-profile comparison. Both allowances apply to the overall
height and width. For a requirement of 0.15 mm on each opposing face,
enter 0.3 mm total on that axis. Unspecified allowances default to zero.

At an 82 × 43 mm opening, the 76 × 43 × 7.2 mm stock can reach a
manufactured width of 43.2 mm. Including the 0.3 mm assembly reserve
puts it 0.5 mm over the available width. None of the three candidates
passes. Increase the opening to 82 × 43.5 mm with
`--layout-stock-envelope-m .082 .0435`. The 76 × 43 × 7.2 mm section
now qualifies with 5.5 mm height headroom and zero width headroom
after satisfying both allowances.

The candidate report retains nominal margins and records maximum
manufactured dimensions and signed remaining fit margins separately.
The candidate CSV includes these fields when an allowance is supplied.
The allowances qualify fit within a fixed opening. Startup stresses,
mass and motion still use the specified section geometry and wall cases.

#### Recheck startup loads at reduced outer dimensions

Add `--layout-stock-undersize-m .0002 .0002` to the 82 × 43.5 mm
opening study to test an additional manufactured section with both
overall dimensions 0.2 mm below nominal. For each nominal profile
the solver rebuilds the arm with that section and recovers the loaded
layout endpoints. At the reduced dimensions it recomputes mass,
gravity holding demand, static stress and displacement, and zero-speed
startup joint demand, root stress and TCP bending for the same specified
wall cases and loads.

Selection requires both endpoint designs to qualify. The selected
stock, mass ranking, stock-envelope margins and Pareto objective values
refer to nominal stock. Read `undersize_case` for the reduced stock's
separate mass, governing pose, load and rejection reasons. A reduced
wall case that cannot form a valid section disqualifies that gauge.
The candidate CSV includes reduced dimensions, mass and signed stress
and bending margins. This option assesses the nominal and simultaneous
reduction cases. Intermediate dimensions, independently varied height
and width, and inter-pose clearance on the smaller arm require their
own assessment.

In the +4 mm offset-grip group, the 76 × 43 × 7.2 mm stock clears the
370 µm startup bending limit by 0.820 µm at nominal outside dimensions.
Reducing the section to 75.8 × 42.8 mm changes its nominal-wall mass from
0.681517 to 0.678911 kg. With the 7.0 mm wall at the extended pose,
the reduced section reaches 370.219 µm at the working point and
exceeds the limit by 0.219 µm. The 86 mm profile remains outside the
installation envelope, and the 82 mm profile still fails bending.
This three-profile catalog therefore returns `no_match`.

#### Screen independent outside-dimension losses

In the same offset-grip catalog run, use both options below.

```sh
--layout-stock-undersize-m .0002 .0002 --layout-stock-undersize-corners
```

For the 76 × 43 mm profile this checks four outside dimensions, in mm:
76 × 43, 75.8 × 43, 76 × 42.8 and 75.8 × 42.8. Each geometry uses
the same wall gauges, loads, endpoint recovery and startup criteria.
Selection requires every case to pass. The nominal stock identity,
mass ranking and installation-envelope calculation stay tied to the
catalog drawing. The calculation samples four corners of the dimension
tolerance rectangle. It does not establish extrema in the interior.

In the JSON, `undersize_corners` records each reduced section's checks
and `governing_dimension_cases` identifies the least signed stress and
bending headroom among all four sections, including the pose and wall
at that limit. A missing result is listed under `unassessed_cases`.
The candidate CSV reports the governing outside dimensions, case and
signed margin for each measure. Inter-pose clearance uses the nominal
outside dimensions.

With the +4 mm forearm extension and 7.2 mm nominal wall, the peak
working-point displacements are 369.180 µm at nominal dimensions,
369.878 µm for height loss alone, 369.518 µm for width loss alone
and 370.219 µm for both losses. Either single loss passes 370 µm.
Together the losses exhaust the bending allowance at extension with
a 7.0 mm wall. The root stress there is 4.688 MPa, leaving 2.312 MPa
under the 7 MPa ceiling. The catalog returns `no_match`.

#### Specify spare startup torque at every joint

With `--layout-stock-undersize-corners`, the JSON joint witness under
`governing_dimension_cases` gives the smallest absolute rating margin
in N·m across all six axes, recovered poses, specified walls and four
outer dimensions. The required rating already includes the specified
torque reserve. The separate `governing_startup_joint` field identifies
the highest fractional utilization at nominal outside dimensions.
A lightly rated joint can govern the absolute margin even when a
different joint uses a larger fraction of its rating.

Add `--layout-stock-joint-headroom-nm 0.63` to require at least another
0.63 N·m on **every** axis before ranking stock. The candidate CSV gives
the governing joint, rating, required rating, pose, wall thickness and
outside dimensions. Its `extra_joint_headroom_remaining_nm` subtracts
the requested allowance. An unassessed dimension case cannot qualify.

For the same +4 mm extension and three-profile study, set the opening
to `--layout-stock-envelope-m .087 .049` while retaining the 0.2 mm
oversize, 0.3 mm installation clearance and four undersize cases.
The 86 × 48 × 4.5 mm option passes the fit and structural checks.
At nominal outside dimensions and 4.7 mm actual wall, the extended
pose requires a shoulder rating of 194.870670 N·m against 195.5 N·m
installed. Its 0.629330 N·m spare falls 0.000670 N·m short of the
illustrative 0.63 N·m allowance. This is the only failed check for
that profile. The other two profiles also fail bending, leaving
`no_match` in this catalog.

#### Compare two workpiece loads at the same grip

Add `--layout-extra-payload-kg 0.1` to the profile comparison to load
each named layout with its specified workpiece mass and again with an
additional 100 g at its specified workpiece center. The tool keeps
its separate mass and center. Each assessment repeats the same wall,
outer-dimension, pose, geometry, structural and actuator checks.
Selection requires both workpiece masses to qualify. The calculation
assesses two load cases at the same grip; a mechanically different
workpiece needs its own attachment geometry and mass distribution.

Read `payload_cases.nominal` and `payload_cases.high` for the mass,
center, verdict, rejection reasons and dimension witnesses. The candidate
CSV reports both load verdicts and both sets of stress, working-point
bending and startup torque headroom. Ranking uses nominal forearm stock
mass and the nominal-load Pareto measures among jointly eligible stocks.

Use the 87 × 49 mm opening from the preceding example with
`--layout-stock-joint-headroom-nm .5 --layout-extra-payload-kg .1`.
At +4 mm extension the 86 × 48 × 4.5 mm option passes at 20.6 kg with
0.629330 N·m spare on the shoulder. At 20.7 kg it requires
195.771137 N·m against a 195.5 N·m rating, before the additional
0.5 N·m allowance. The peak TCP displacement increases from 366.875
to 368.583 µm; peak root stress rises from 5.176 to 5.200 MPa. Both
structural checks pass at high load. The joint rating rejects the stock.

#### Size the six output drives for both workpiece loads

When `--layout-extra-payload-kg` is present, each stock candidate
includes `required_startup_ratings_by_joint`. For each axis the solver
takes its greatest required startup rating across both workpiece masses,
all requested outside dimensions, wall cases and recovered poses. It adds
the requested absolute torque allowance after applying the fractional
reserve to the load and rounds the result upward to a representable
rating. The maxima for different axes can occur at different poses.
The report retains each axis's own payload, section, wall, pose and
governing acceleration.

Compare `required_installed_rating_nm` with the installed value.
`upgrade_nm` is the additional capacity needed on that axis.
`signed_spare_nm` is negative for an undersized drive. If a required
case could not be assessed, the report lists the missing load and
dimension cases and withholds the six-axis recommendation. The candidate
CSV includes per-axis ratings and upgrades and a JSON cell containing
the witnesses. These are output-shaft ratings for the specified
zero-speed startup loads. The structural and geometry checks retain
their own verdicts.

For the 86 × 48 × 4.5 mm example with 100 g added and 0.5 N·m of
extra allowance, the six required ratings in joint order are 1.571,
196.272, 133.820, 9.957, 56.869 and 8.223 N·m, each rounded up to
0.001 N·m. Only the shoulder needs an upgrade from the installed set.
Its unrounded requirement is 196.27113665362336 N·m at 20.7 kg,
nominal outside dimensions, a 4.7 mm wall and the extended pose.
Replace the earlier ratings with
`--limits-nm 10 196.271137 145 15 69 15`. With this single change,
the +4 mm extension qualifies at both workpiece masses.

#### Compare named motor and gearbox combinations

The startup drive catalog reads one assessed six-axis rating record from
a profile comparison JSON or candidate CSV. Identify the stock by layout,
forearm length change, nominal outside height, width and wall. The
following example uses the published 81.5 × 42.5 × 6 mm offset-grip
stock. The catalog values are illustrative design inputs.

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-drives.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006
```

The shoulder requires 195.578891 N·m at the output and a separate
1.1 rad/s output speed. Only `Revised 50` passes. Its input inertia
of 0.0005 kg·m² adds 0.075 N·m at a 3 rad/s² joint acceleration.
The resulting motor torque bound is 4.421198 N·m against a 4.5 N·m
rating. The motor must also reach 55 rad/s against a 60 rad/s cap.
The five other shoulder combinations fail independently on gearbox
torque, motor torque, motor speed, ratio compatibility and gearbox
output speed. Each other axis has one qualifying combination.

Each named combination specifies its own positive ratio magnitude,
gearbox output torque rating, motor startup torque rating, maximum
motor speed and blocked output torque transfer factor. This last input
is the fraction of ideal output torque available at startup. Use a
justified value for the applicable torque directions. Optional
`allowed_ratios` limits compatibility on a given axis, and
`output_speed_rating_rad_s` limits an individual gearbox's output speed.

If rotor or input-side gear inertia is significant, supply
`maximum_abs_startup_acceleration_rad_s2` on the axis and
`input_inertia_kg_m2` on each of its combinations. The motor torque
bound adds input inertia × ratio × absolute joint acceleration to the
required output rating divided by ratio and blocked transfer factor.
Opposing torques may cancel in a signed transient calculation. The
provided acceleration bound must cover every assessed startup. The
reader rejects a bound smaller than a named acceleration in a saved
coupled witness. Without inertia inputs the report leaves the inertia
contribution unassessed. The speed test in this example is kinematic. Add steady operating points
to check running torque. Thermal duty, electrical power, backlash,
installation fit and changes in installed mass require separate checks.

#### Check steady operating points on a motor torque–speed curve

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-running.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006
```

The two shoulder points are a 180 N·m lift at 0.6 rad/s and a 170 N·m
carry at 1.1 rad/s. At the 50:1 ratio and 0.9 running transfer
efficiency, the carry requires 3.777778 N·m at 55 rad/s on the motor.
`Revised 50` provides 3.7 N·m there, leaving a 3.5 N·m deficit at the
output. `Sustained 50` provides 3.9 N·m, leaving 5.5 N·m of output
torque headroom from the motor curve. Both meet the lift point. Only
`Sustained 50` qualifies for the shoulder across both running points
and the preceding startup checks.

Declare `running_points` on each axis to be assessed, with a unique
name, output torque magnitude in N·m and positive output speed in
rad/s. Supply each candidate's `running_transfer_efficiency` and
`motor_running_curve` as ordered pairs of motor speed (rad/s) and
available motor torque (N·m). Use a piecewise-linear envelope supported
by the data over every segment. The solver interpolates only between
supplied knots, checks with exact arithmetic on the input values and
rounds the reported available torque downward. Missing data or an
uncovered speed excludes the candidate from that axis. Each point
also checks the motor speed cap, the gearbox output torque rating
and any specified gearbox speed cap.

These are prescribed steady motoring loads. At constant speed the
inertial acceleration term vanishes. Select curves and transfer factors
appropriate to the duty and cooling conditions. Braking, transient
acceleration, cycle heating and operation between requested points
require separate evidence.

#### Screen a repeated lifting cycle by motor RMS torque

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-duty.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006
```

The 12 s shoulder cycle spends 2 s lifting at 4 N·m motor torque, 5 s
carrying at 3.777778 N·m, 3 s holding at 2.222222 N·m and 2 s unloaded.
The RMS motor torque is 3.138110 N·m. `Sustained 50` passed both
running points but exceeds its illustrative 3.1 N·m continuous rating
by 0.038110 N·m. `Cycle 50` passes the startup, running and duty
checks with 0.161890 N·m remaining against its 3.3 N·m rating.

An axis's `duty_cycle.running_s` maps running point names to seconds
per cycle. An optional `hold` supplies `duration_s` and the output
torque required at standstill. `unloaded_dwell_s` supplies time at
zero motor torque. Each assessed drive needs `motor_continuous_torque_nm`.
The solver divides each running load by ratio and running efficiency,
and the holding load by ratio and blocked torque transfer factor. It
sums motor torque squared times duration, divides by total cycle time
and takes the square root. It checks hold demand against the gearbox
output and peak motor torque ratings as well. Time averaging leaves
each startup, speed and running-curve requirement in force.

This RMS result is a thermal screening proxy for a motor whose torque
is proportional to winding current under the specified conditions.
It does not predict winding temperature. Represent every loaded
interval, including powered holds. Unloaded dwell assumes an external
support or another condition giving zero motor torque. Acceleration
phases, speed-dependent losses, cooling, and temperature-dependent
ratings require their own model or measurements.

#### Size the common unloaded dwell for a six-axis cycle

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-timing.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006
```

Add top-level `"cycle_timing": {"maximum_period_s": 12.4}` to a drive
catalog with an explicit duty on every axis. All six schedules must
start with the same total period. Durations and the deadline use the
decimal values in the input. Use an empty timing object to omit the
deadline. The unloaded extension is simultaneous on every axis and
assumes zero shaft torque during that extension.

For each drive, the least acceptable period is its sum of squared
motor torque times duration divided by its squared continuous rating,
subject to the original cycle length. The solver excludes independently
failed peak torque, speed, ratio compatibility and running-point checks.
It takes the shortest attainable period on each axis, then the longest
of those six periods. An axis with zero continuous rating can admit a
finite period only with zero integrated squared torque. Missing evidence
and incompatible schedules are reported explicitly. Original cycle
verdicts remain available beside the proposed schedule.

In the offset-grip study, the shoulder requires a 12.296862 s period
and the elbow requires 12.435606 s. The elbow therefore sets the common
extension. An additional 0.435606 s meets all six RMS limits using `Sustained 50` at the
shoulder and `Elbow 50` at the elbow, but exceeds the 12.4 s deadline
by 0.035606 s. `passing_drives_by_axis` refers to this proposed period.
Its parts cannot be credited with meeting the shorter deadline. The
sizing addresses only the supplied constant-load duty segments and
the stated continuous torque limits.

#### Size a continuous motor rating to meet the cycle deadline

The preceding command also emits `cycle_timing.deadline_rating_sizing`.
It preserves the loaded portions of every cycle and assigns the remaining
time up to `maximum_period_s` to unloaded dwell. The required continuous
rating for each drive is the square root of its time-integrated squared
motor torque divided by that deadline. The reported rating rounds upward.
Use the absolute `required_motor_continuous_torque_nm` for a catalog
lookup and `upgrade_nm` for the increase above the installed rating.

At 12.4 s the elbow requires 1.5522237744467728 N·m continuous against
1.55 N·m installed. The shoulder requires 3.087081 N·m against 3.1 N·m.
The elbow is the only axis needing a higher continuous rating. At each
axis, `minimum_upgrade_drives` lists all assessed candidates tied for
the least increase. A higher continuous rating cannot repair a failed
peak torque, speed or compatibility check. An unreported installed
rating prevents an upgrade comparison. If the fixed duty already exceeds
the deadline, the report gives the timing shortfall.

#### Price six available drives at the specified cycle deadline

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-cost.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006
```

At 12.4 s, the lowest-priced qualifying set costs **USD 1,440**. The
base, shoulder and three wrist drives cost USD 120, 500, 140, 220 and
110 respectively. Either `Elbow Plus 50` or `Elbow Flex 50` supplies
the elbow for USD 350, giving two equally priced sets. The cheaper
`Elbow 50` would require a higher continuous rating and `Backorder 50`
is marked unavailable. Neither enters the price comparison.

Set `cycle_timing.cost_selection.currency` and `maximum_period_s`.
Each catalog drive may supply a nonnegative `unit_cost` in that single
currency. An available drive needs its installed ratings to cover the
fixed startup, running, hold and RMS requirements at the deadline.
Set `available: false` for an unavailable part. Omission assumes the
listed part can be purchased. The calculation sums one independent
unit per axis. Inventory quantities shared between axes, freight,
volume discounts and integration costs are outside this estimate.

Read `cycle_timing.cost_selection.axes` for all lowest-price ties on
each axis and `combination_count` for the number of priced sets at that
total. Missing or null prices on otherwise feasible drives and missing
engineering data are reported separately. `priced_assessed_only` means
the total is the lowest among the assessed, priced entries. If an axis
has no priced feasible option, the six-axis total is left empty.

#### Find the fastest cycle within a six-drive budget

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-cost.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006 \
  --budget 1440
```

At USD 1,440 the fastest qualified cycle is 12.296862 s, including
0.296862 s of simultaneous unloaded extension. The two lowest-cost
sets at this period use the `Sustained 50` shoulder and either `Elbow
Plus 50` or `Elbow Flex 50`. Both meet the 12.4 s deadline. At USD
1,439 the fastest period increases to 12.435606 s and misses the
deadline. The least expensive installed set at any finite period costs
USD 1,410. A USD 1,300 budget therefore falls short by USD 110.

Set `cycle_timing.cost_selection.budget` in the catalog, or override
it with `--budget` in the declared currency. The search considers
the periods where an available, priced drive first meets its RMS limit
and all independent checks. It selects the fastest period at which
one drive per axis fits the total budget. An optional deadline gives
a separate pass/fail result for that period.

`least_cost_drives_by_axis` lists tied minima at the fastest period.
For alternatives at that same period, choose one part per axis from
`alternative_premiums_by_axis`. The sum of the premiums must fit
`remaining_budget`. Individual substitutions share that one budget.
`coverage_gaps` records missing prices or engineering evidence.
With gaps, the reported period and shortfall describe the assessed,
priced part of the catalog.

#### Compare the cost and period of all nondominated drive sets

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-cost.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006 \
  --budget 1440 --cost-cycle-frontier
```

| Period (s) | Minimum cost (USD) | Sets at that cost | Axis requiring the extension | Meets 12.4 s | Within USD 1,440 |
|---:|---:|---:|---|---|---|
| 12.000000 | 1,590 | 1 | Base cycle | Yes | No |
| 12.198366 | 1,530 | 1 | Elbow | Yes | No |
| 12.296862 | 1,440 | 2 | Shoulder | Yes | Yes |
| 12.435606 | 1,410 | 1 | Elbow | No | Yes |

Request `cycle_timing.cost_selection.pareto_frontier` in the input or use
the CLI flag above. The calculation sweeps the finite cycle durations
where an available, priced drive first meets its RMS ceiling and all
independent constraints. After all six axes have stock, a point enters
the frontier only when the minimum total cost drops. The optional
budget and deadline annotate the resulting points without removing
alternatives.

At each point, take one of the tied `least_cost_drives_by_axis` for
each axis. `limiting_axes` includes any axis that requires the full
unloaded extension in at least one such set. `always_limiting_axes`
includes axes that require it in every tied set. No extra dwell is
required at the original base period. A frontier with incomplete
evidence includes `coverage_gaps` and applies only to its priced,
assessed candidates.

#### Export a six-axis drive bill of materials

```sh
python -m projects.manipulator.startup_drive_catalog \
  docs/physical_ai/offset-grip-axis.csv docs/physical_ai/offset-grip-cost.json \
  --layout offset_grip --length-change-m .004 --profile-m .0815 .0425 .006 \
  --budget 1440 --frontier-point 3 --choose-drive j3_elbow 'Elbow Flex 50' \
  --export-drive-bom /tmp/offset-grip-flex-bom.csv
```

Frontier points are numbered from one in increasing cycle time. At the
third point, select the Flex elbow explicitly to resolve the USD 350
tie. The six quantity-one rows sum to USD 1,440. At the selected
12.296862 s period the shoulder requires 3.1 N·m RMS against its
3.1 N·m continuous rating. The Flex elbow requires 1.558720 N·m RMS
against 1.565 N·m.

The CSV records each unit's ratio, price, governing startup output
rating, motor torque and speed requirements, and installed ratings.
Cycle RMS is recomputed at the chosen period. The stock dimensions,
input paths, budget, deadline and point number identify the study.
Give a new destination filename for each export. Every axis with tied
choices needs one explicit selection. A point outside the budget or
deadline is rejected. If unrelated catalog prices or assessments are
missing, the coverage column preserves that limitation.

#### Estimate the gravity load of the selected drive housings

```sh
python -m projects.manipulator.drive_mount_gravity \
  docs/physical_ai/offset-grip-flex-bom.csv \
  docs/physical_ai/offset-grip-flex-masses.json \
  docs/physical_ai/offset-grip-mount-poses.json

python -m projects.manipulator.drive_mount_gravity \
  docs/physical_ai/offset-grip-plus-bom.csv \
  docs/physical_ai/offset-grip-plus-masses.json \
  docs/physical_ai/offset-grip-mount-poses.json
```

The two USD 1,440 bills use the same +4 mm forearm extension. With
the illustrative masses supplied here, Flex has 6.30 kg of drives,
of which 1.10 kg is fixed to the base. Plus has 6.10 kg, including
the same base drive. At extension the six Flex drives add a signed
+7.756381 N·m of shoulder holding torque. Plus adds +7.426802 N·m.
The heavier elbow housing therefore adds 0.329579 N·m to the
shoulder. Both BOMs add +3.000609 N·m at the elbow because the
changed housing sits on the elbow's parent link.

The mass file identifies one selected drive per axis, with `mass_kg`
and an optional `offset_parent_m` vector. The offset is measured from
the joint origin along the parent link axes. For the base-mounted
drive those axes are the fixed world frame. The pose file maps names
to six joint angles in radians. The BOM supplies the nominal forearm
section and length change. At each pose the calculation applies the
drive weight at its center of mass and sums the balancing moment on
its supporting axes. The report retains signed per-drive contributions
and the pose of each largest absolute increment.

The calculation accounts only for the six supplied housing masses.
The fixed base unit contributes to installed mass and carries no
actuated holding torque. Arm links, tool and workpiece belong in
the baseline static model. Combine signed moments only at matching
poses and only for masses absent from that baseline. Rotor and
housing acceleration, fastening compliance, thermal duty and any
moving output-side portion need additional modeling. The four sample
poses give discrete static results.

#### Combine housing, arm, tool and workpiece gravity at matching poses

```sh
python -m projects.manipulator.drive_mount_gravity \
  docs/physical_ai/offset-grip-flex-bom.csv docs/physical_ai/offset-grip-flex-masses.json \
  docs/physical_ai/offset-grip-mount-poses.json --static-loads docs/physical_ai/offset-grip-static-loads.json
```

The load file specifies a 0.5 kg tool and 20.61 kg workpiece at
separate tool-frame centers. It supplies the 32 × 32 × 4 mm flange
section. The forearm follows the nominal BOM dimensions and length
change. Other links use the starting sections unless overridden in
`section_overrides_m`. The material density comes from the arm model.

At extension the Flex shoulder holds +3.996994 N·m from the links,
+7.756381 N·m from the housings, +3.084191 N·m from the tool and
+124.098645 N·m from the workpiece, totaling +138.936212 N·m.
Across the four poses the tightest peak margin is at the tilted tool
roll, where −9.172431 N·m leaves 0.277569 N·m against the blocked motor
peak capability. All sampled joints pass both gearbox and peak motor
ratings. Under the continuous-rating proxy, the extended Flex elbow
demands +91.802899 N·m against 70.425 N·m
of blocked continuous output capability, leaving a 21.377899 N·m
shortfall.

For each axis, `static_holding` sums signed components at the same
pose before comparing the magnitude with the gearbox rating and the
motor rating multiplied by reduction ratio and blocked transfer factor.
It reports both the least absolute output headroom and the highest
peak utilization. These are sampled, unreserved gravity checks.
Confirm the motor's actual standstill continuous rating and thermal
conditions before using the continuous proxy for a prolonged hold.
The link mass calculation covers the modeled tube stock. Supply only
additional drive hardware absent from that stock.

#### Find the static workpiece mass range at a fixed grip

Append `--size-static-payload` to the preceding command with the same
BOM, housing masses, four poses and static load file. At each joint
and pose the holding torque is affine in workpiece mass. Its fixed
term contains link, housing and tool gravity. Its signed slope is the
holding moment from 1 kg at the specified workpiece center. Intersecting
both signed rating inequalities over all poses and axes gives the
nonnegative payload range.

For both Flex and Plus the peak range is approximately **0 to 21.236412 kg**.
Using the motor continuous ratings as standstill proxies yields
approximately **0 to 12.096451 kg**. The tilted tool-roll axis governs
both upper limits on the negative-torque side. Its fixed moment is
−0.0399525 N·m and its slope is −0.4431091 N·m/kg. The corresponding
output caps are 9.45 and 5.4 N·m. Changing the upstream elbow housing
does not change that wrist moment.

Read `static_holding.payload_capacity` for both intersections, the
individual joint ranges, lower and upper witnesses, and constant
overloads. Opposing fixed and workpiece moments can impose a positive
minimum mass. A feasible range with a null maximum is unbounded in
this model. Missing continuous ratings leave the full continuous
range unassessed. These bounds cover gravity holding at the specified
poses and grip. Link strength, TCP deflection and dynamic loads need
separate checks.

#### Find permitted payload center coordinates at fixed mass

```sh
python -m projects.manipulator.drive_mount_gravity \
  docs/physical_ai/offset-grip-flex-bom.csv docs/physical_ai/offset-grip-flex-masses.json \
  docs/physical_ai/offset-grip-mount-poses.json --static-loads docs/physical_ai/offset-grip-static-loads.json \
  --size-payload-com-axis z
```

For the 20.61 kg workpiece, keep the tool-frame x and y coordinates
at 10 and 61 mm. The peak output limits admit a z coordinate from
−46.755547 to +2.057572 mm across the four poses. Tool roll governs
both ends. No z coordinate satisfies all continuous-rating proxies.
The report identifies constant overloads and the bounding poses.

Use `x`, `y` or `z` to size one absolute tool-local coordinate with
the other two held at their input values. For example, varying y
alone with x = 10 mm and z = 0 gives a peak range of 1.526367 to
62.854009 mm. Combining independently computed coordinate endpoints
would change several lever arms together and requires a new assessment.
The range covers gravity holding with the supplied grip geometry,
housing masses and poses. Moving the center does not move the TCP or
reevaluate structural deflection, gripper contact or swept clearance.

#### Move the workpiece center along a specified tool-frame line

Replace the coordinate option in the previous command with
`--size-payload-com-direction 0 1 -1`. The solver normalizes the vector
and measures signed distance in metres from the input workpiece center.
For an input center of (10, 61, 0) mm, positive travel increases y
and decreases z by the same amount. A 10 mm move changes each of those
coordinates by 7.071 mm in magnitude.

With the 20.61 kg Flex example, the four-pose peak range extends from
−61.349603 mm to +26.502301 mm along that line. The tool-roll joint
governs the negative endpoint at the primary pose and the positive
endpoint at the tilted pose. No distance on this line meets every
continuous-rating proxy. Query
`static_holding.payload_com_direction_capacity` for both intersections,
the normalized direction and the limiting joint, pose and torque side.
The computed bounds include the change in all three moment arms along
one path. They apply only to the specified mass, line and poses.

#### Restrict the center-travel line to a fixture envelope

Add the two options below to the previous Flex holding command. They
specify a tool-frame line and a closed box in metres, with the three
minimum coordinates followed by the three maxima.

```sh
--size-payload-com-direction 0 1 -1 --payload-com-box-m 0 .04 -.03 .02 .09 .03
```

At 20.61 kg the line alone admits peak holding distances from
−61.350 to +26.502 mm. The fixture allows −29.698 to +41.012 mm.
Their intersection is **−29.698 to +26.502 mm**. The negative
endpoint reaches the fixture's y minimum of 40 mm. The positive
endpoint reaches the tilted tool-roll torque limit before the
opposite fixture face. The combined continuous-rating proxy remains
infeasible.

Read `payload_com_direction_capacity.fixture_box` for the geometric
interval and both combined holding intervals. The torque-only ranges
remain available alongside the fixture result. All faces and joints
tying an endpoint are reported. A line parallel to and outside any
face misses the box. A line lying on a face records that coincidence
without imposing an additional travel limit. An input center outside
the box can still enter it at nonzero travel. The box restricts
admissible center positions only. It supplies no evidence about
gripper contact, friction or collision clearance.

#### Include independent center-placement errors

For the preceding 20.61 kg Flex line and fixture, add
`--payload-com-tolerance-m .00025 .0005 .00075`. These three
nonnegative numbers are independent tool-frame half widths in metres.
The admissible **commanded** travel contracts to −28.991 through
+9.695 mm under the peak holding limits and the fixture. For every
command in that interval, the model permits all offsets within
±0.25 mm in x, ±0.5 mm in y and ±0.75 mm in z.

Using `--payload-com-tolerance-m .001 .002 .003` instead makes the
combined peak interval empty. Torque alone requires −49.611 through
−40.728 mm, while the eroded fixture permits −26.870 through +38.184 mm.
Merely checking that the reference center lies inside the fixture
would miss this conflict.

For a torque gradient `g` and placement half widths `t`, the greatest
absolute torque at a commanded distance equals the absolute nominal
torque plus the sum of `abs(g[i]) * t[i]`. The solver checks the two
extreme signed moments and records a realizing offset at a limiting
nonzero-support constraint. It also moves each allowed fixture face
inward by the corresponding half width. Independent bounded position
errors apply to the workpiece center only. No probability distribution
or uncertainty in orientation, payload mass or joint angle is assumed.
Read `payload_com_direction_capacity.placement_tolerance` for these
results alongside the nominal intervals.

#### Size workpiece mass for uncertain center placement

```sh
python -m projects.manipulator.drive_mount_gravity \
  docs/physical_ai/offset-grip-flex-bom.csv docs/physical_ai/offset-grip-flex-masses.json \
  docs/physical_ai/offset-grip-mount-poses.json --static-loads docs/physical_ai/offset-grip-static-loads.json \
  --size-static-payload --payload-com-tolerance-m .001 .002 .003
```

At the nominal workpiece center (10, 61, 0) mm, the peak holding limit
is 21.236412 kg. Independent uncertainties of ±1, ±2 and ±3 mm reduce
the range that passes throughout the placement box to **0–19.716256 kg**.
The continuous-rating proxy admits **0–11.230557 kg**. Thus the
20.61 kg workpiece passes the nominal peak screen but exceeds the
placement-robust upper limit by 0.893744 kg. The tilted tool-roll joint
sets both bounds. A limiting offset is (−1, +2, +3) mm, where the signed
workpiece moment is −0.477274 N·m/kg. The Plus BOM gives the same limits.

For each joint and sampled pose the solver uses the smallest and largest
workpiece torque **per kg** over the uncertainty box, then intersects
both affine torque inequalities over nonnegative mass. The placement
term scales with the unknown workpiece mass. Read
`payload_capacity.placement_tolerance` for the system and per-joint
intervals and witness offsets. This mass study refers to the fixed
nominal center. A separately requested directional study varies the
center at the specified input mass.

#### Include a separate fixture in the gravity model

```sh
python - <<'PY'
import json
from pathlib import Path
source = Path("docs/physical_ai/offset-grip-static-loads.json")
load = json.loads(source.read_text())
load.update(fixture_mass_kg=0.75, fixture_com_m=[0.04, 0.015, 0.025])
Path("/tmp/offset-grip-with-fixture.json").write_text(json.dumps(load))
PY
python -m projects.manipulator.drive_mount_gravity \
  docs/physical_ai/offset-grip-flex-bom.csv docs/physical_ai/offset-grip-flex-masses.json \
  docs/physical_ai/offset-grip-mount-poses.json --static-loads /tmp/offset-grip-with-fixture.json \
  --size-static-payload --payload-com-tolerance-m .001 .002 .003
```

An illustrative 0.75 kg fixture at tool-local (40, 15, 25) mm adds
+4.736612 N·m to the extended shoulder. Total shoulder gravity demand
becomes +143.672824 N·m. In the tilted pose the fixture adds
−0.204448 N·m at tool roll. For ±(1, 2, 3) mm of workpiece center
uncertainty, peak workpiece capacity falls from 19.716256 to
19.287891 kg and continuous proxy capacity falls from 11.230557 to
10.802191 kg.

Supply `fixture_mass_kg` and `fixture_com_m` together for fixture
hardware excluded from the tool mass. Each joint reports its fixture
contribution under `components_nm.fixture_nm`. The fixture remains
fixed in the tool frame when a study varies the workpiece mass,
coordinate, travel or placement error. The optional fixture box
continues to describe allowed workpiece center positions independently
of this mass.

#### Derive fixture mass from a solid rectangular block

```sh
python - <<'PY'
import json
from pathlib import Path
load = json.loads(Path("docs/physical_ai/offset-grip-static-loads.json").read_text())
load["fixture_block"] = {"dimensions_m": [0.100, 0.050, 0.020],
                         "center_m": [0.040, 0.015, 0.025], "density_kg_m3": 2700}
Path("/tmp/offset-grip-solid-block.json").write_text(json.dumps(load))
PY
python -m projects.manipulator.drive_mount_gravity \
  docs/physical_ai/offset-grip-flex-bom.csv docs/physical_ai/offset-grip-flex-masses.json \
  docs/physical_ai/offset-grip-mount-poses.json --static-loads /tmp/offset-grip-solid-block.json \
  --size-static-payload --payload-com-tolerance-m .001 .002 .003
```

The full dimensions follow tool x, y and z. The block has a volume of
0.000100 m³ and, at the specified uniform density, a mass of 0.270 kg.
Its geometric center supplies the fixed center of mass. In the Flex
example this block adds +1.705180 N·m at the extended shoulder.
Across the four study poses and ±(1, 2, 3) mm workpiece placement
errors, the peak workpiece capacity is 19.562045 kg.

Use either the block specification or the separate fixture mass and
center fields in a load file. The report preserves the design inputs
and derived mass under `static_holding.fixture_block`. A fixture with
holes, fasteners or nonuniform stock needs a measured or independently
computed mass and center. Collision clearance and mounting strength
require geometry checks beyond this gravity calculation.

#### Drill circular through holes along tool x

Add `"through_holes_x": [{"center_yz_m": [0.027, 0.028], "diameter_m": 0.010}]`
inside the preceding `fixture_block` object and rerun the same command.
The bore center coordinates are absolute positions in the tool frame.
Each bore runs the full x dimension, with a constant circular section.

For the 100 × 50 × 20 mm block, this eccentric 10 mm bore removes
7.853982 cm³. At 2,700 kg/m³ the remaining fixture weighs 0.248794 kg.
Its center of mass moves from (40, 15, 25) to (40, 13.977191, 24.744298)
mm. The extended shoulder fixture torque falls from 1.705180 to
1.571256 N·m. With the same placement errors the peak workpiece
capacity is 19.578902 kg.

The gravity model subtracts each cylindrical volume and its first
moment. In the report, `center_m` identifies the stock center and
`com_m` identifies the remaining material's center of mass for bored
stock. All bores must fit in the stock's yz rectangle and have disjoint
interiors. Exact tangency is allowed and gives zero ligament at the
contact. Strength, fastener engagement and machining clearances
require a separate assessment.

### Project fixture bores onto the hollow flange

The offset-grip flange is a 32 × 32 × 4 mm rectangular tube. Four 3 mm bores
at tool coordinates (Y, Z) = (±14, ±10) mm leave 0.5 mm to both the outside
and the inner opening in the nominal end section. Reproduce the check from
the repository root using the first published drilled block.

```sh
d=docs/physical_ai
jq --slurpfile study "$d/offset-grip-drilled.json" \
  '.fixture_block = $study[0][0].block' "$d/offset-grip-static-loads.json" \
  > /tmp/daedalus-flange-projection.json
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-flange-projection.json \
  --check-fixture-flange --hole-position-tolerance-yz-m .0002 .0002 \
  --hole-diameter-oversize-m .0004 | jq '.static_holding.fixture_flange_projection'
```

Each center may shift independently by 0.2 mm along either coordinate.
The largest diameter is 3.4 mm. The minimum outer margin and minimum
inner-void margin are both **+0.100 mm**, with all four bores tied.
At +0.6 mm diameter oversize both margins reach zero, which counts as
geometric tangency. A positive margin represents remaining projected material.
A negative margin identifies a disk that crosses a boundary or lies beyond it.

The projection uses the selected flange height along tool Y and width along
tool Z. The worst center for the inner opening is the point in the tolerance
box nearest the section center on each axis. Outside an opening corner, the
clearance follows the Euclidean distance to that corner. Each bore records
separate witness centers for the outside and opening. This planar check
assumes sharp rectangular corners and coaxial projection along tool X. The
gravity calculation retains the specified nominal bore geometry. Strength,
thread engagement, axial contact, and fastener fit require separate evidence.

#### Measure corner clearance on a rounded flange

Add `--flange-outer-radius-m .008 --flange-inner-radius-m .004` to the
preceding command to model 8 mm outside and 4 mm inside corner fillets on the
32 × 32 × 4 mm tube. The nominal bores clear both boundaries. With the same
±0.2 mm center tolerances and 0.4 mm diameter increase, the worst bore disk
extends **0.278754 mm past the outside** and retains **0.372891 mm of clearance
to the opening**. All four bores have the same margins by symmetry. The outside
fillet changes the design decision despite the positive straight-face margins.

Each radius describes a circular corner tangent to its two neighboring faces.
Omitted radii default to zero. The opening must lie strictly inside the outer
profile, including along the section diagonal. Clearances use distance to the
rounded profile at the adverse hole center. Zero outside radius retains the
four-face margin convention of the square-corner check. Radii apply only to
the projected end section. The arm mass and holding calculation use the
original section properties.

#### Can a straight shank pass through both bores?

A hole in the flange wall can have enough material around it and still miss
its mating plate bore. The following study pairs the four plate holes from
the preceding example with four flange holes in the same tool YZ frame. The
order of `flange_centers_yz_m` must match the fixture block's bore list.

```sh
cat > /tmp/daedalus-paired-bores.json <<'JSON'
{
  "shank_diameter_m": 0.0028,
  "plate_min_diameter_m": 0.003,
  "flange_min_diameter_m": 0.003,
  "plate_position_tolerance_yz_m": [0.00005, 0.00005],
  "flange_position_tolerance_yz_m": [0.00005, 0.00005],
  "flange_centers_yz_m": [[-0.014,-0.010],[-0.014,0.010],[0.014,-0.010],[0.014,0.010]]
}
JSON
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-flange-projection.json \
  --fastener-fit /tmp/daedalus-paired-bores.json | jq '.static_holding.fastener_fit'
```

Use the maximum shank diameter and the minimum finished bore diameters. A
shank center can move 0.100 mm in either bore. The two disks of possible
shank centers overlap when the axes are at most 0.200 mm apart. Opposite
position errors of 0.050 mm on each part give a worst separation of
0.141421 mm, with **0.058579 mm of offset margin**. The maximum radial
headroom shared by both bores at that separation is 0.029289 mm. Raising
all four position half widths to 0.080 mm gives a separation of 0.226274 mm
and a negative offset margin of −0.026274 mm.

Each passing pair includes a feasible shank center for the reported adverse
hole locations. Tangency counts as a geometric fit with zero clearance.
The parts have a fixed relative pose, and each straight cylindrical fastener
can center independently in parallel, circular, through bores. Threading,
part flotation, coupled installation motion, angular error and joint strength
are outside this calculation. Flange wall margin is reported by the separate
`--check-fixture-flange` option.

#### Relative rotation of the flange hole pattern

Add `"flange_rotation_range_rad": [-0.0017453292519943296, 0.0017453292519943296]`
to the paired-bore JSON above and repeat the command. This allows ±0.1° about
tool +X through Y = Z = 0. Positive rotation carries +Y toward +Z. The
plate is fixed. Both sets of YZ placement errors are independent rectangular
bounds expressed in the fixed tool frame **after** the nominal flange centers
rotate. A hole-location tolerance defined in a rotating flange frame needs
conversion to a suitable fixed-frame bound.

With the four 3 mm bores, 2.8 mm shanks and 0.050 mm half widths on both
parts, the greatest separation rises to 0.171115 mm. The offset margin is
**+0.028885 mm**. Widen the angular interval to ±0.2°
(±0.003490658503988659 radians) and separation reaches 0.200915 mm, exceeding
the allowance by **0.000915 mm**. Each hole reports its governing angle and
the corresponding centers. Different fasteners can govern at different angles.

For each of the four relative translation corners the angular maximum occurs
at an interval endpoint or where the rotating center lies opposite the
translation-adjusted plate center. The calculation checks all three cases
when applicable. The nominal-center reference remains the unrotated,
unperturbed pattern, even when zero lies outside the requested interval.

#### Recover a pattern with one rigid plate adjustment

Set `plate_translation_bounds_yz_m` in the fastener JSON to a lower and upper
tool-frame YZ shift. The adjustment moves all plate bores together and is fixed
before their independent placement errors are realized. Starting with the four
3 mm bores and 2.8 mm shanks above, move every nominal flange bore +0.300 mm
along Y and allow at most ±0.250 mm of plate adjustment along either axis.

```sh
jq '.flange_centers_yz_m = [[-.0137,-.010],[-.0137,.010],[.0143,-.010],[.0143,.010]]
    | .plate_translation_bounds_yz_m = [[-.00025,-.00025],[.00025,.00025]]' \
    /tmp/daedalus-paired-bores.json > /tmp/daedalus-adjustable-bores.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-flange-projection.json \
  --fastener-fit /tmp/daedalus-adjustable-bores.json \
  | jq '.static_holding.fastener_fit | {passes,common_plate_translation}'
```

The original pattern fails. A single adjustment of (+0.250, 0) mm recovers all
four pairs, retaining **0.019722 mm** of offset margin at the adverse error
corners. The algorithm minimizes the largest separation across all bore pairs
and error corners in the allowed shift rectangle. It reports this best shift
even when the available travel cannot recover the pattern. Every shank must
also fit its two minimum bore diameters. This calculation requires zero
relative rotation. It assumes the mounting hardware allows the specified
shift and does not check the shifted plate wall, contact or interference.

#### Verify a prescribed adjustment over flange rotation

The previous +0.250 mm Y adjustment can be checked at every allowed flange
angle. Replace the search box with a single `fixed_plate_shift_yz_m` in the
tool frame. The fixture plate translates once. The flange still rotates about
the original tool X axis and both center tolerances remain in fixed tool YZ.

```sh
jq 'del(.plate_translation_bounds_yz_m)
    | .fixed_plate_shift_yz_m = [.00025,0]
    | .flange_rotation_range_rad = [-.0008726646259971648,.0008726646259971648]' \
    /tmp/daedalus-adjustable-bores.json > /tmp/daedalus-prescribed-bores.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-flange-projection.json \
  --fastener-fit /tmp/daedalus-prescribed-bores.json \
  | jq '.static_holding.fastener_fit | {passes,fixed_plate_correction}'
```

The unadjusted pattern fails. With the specified correction, all four pairs
pass at ±0.05° with **0.005463 mm** of offset margin at the worst bore.
Widening the flange range to ±0.1° gives a **0.008930 mm deficit** with
the same correction. The corrected result records the witness angle and bore
centers for each pair. A failed correction leaves other adjustments untested.

#### Does the plate cover the flange end profile?

Append `--check-plate-footprint --flange-outer-radius-m .008` to the preceding
command with the prescribed +0.250 mm Y shift and ±0.05° flange rotation.
Read `.static_holding.fastener_fit.plate_footprint`. Both before and after the
shift the minimum edge margin is **1.993022 mm**. After the shift, the positive
Y edge has 2.243022 mm of margin and the two Z edges govern. These values
compare the fixture block's **outer footprint** with the flange outer profile
in the tool YZ plane. Holes are excluded from both outlines for this check.

For a rounded rectangle with outer half sizes H and W and corner radius R,
the rotated Y half extent is
`R + (H−R)|cos θ| + (W−R)|sin θ|`. Exchanging H and W gives the Z half
extent. The check maximizes each over the entire angle interval using its
endpoints and any interior critical angle. A negative edge margin is projected
flange overhang. The calculation uses the specified plate edges and rigid
shift. Hole-position tolerances apply to the bores only. Footprint coverage,
bore fit and available contact or bearing area are separate quantities.

#### Circular head clearance on the plate face

Add the following to the paired-bore specification, then repeat the fastener
command with the resulting JSON.

```sh
jq '.head_envelope = {max_head_diameter_m: .006, plate_max_diameter_m: .0032,
    min_shank_diameter_m: .0027}' /tmp/daedalus-paired-bores.json > /tmp/daedalus-head-fit.json
```

Use the maximum circular head diameter, maximum finished plate bore and
minimum shank diameter for lateral clearance. With a 3.2 mm maximum bore
and 2.7 mm minimum shank the head center can move an additional 0.250 mm
radially from the actual bore center. The plate bore may also be misplaced
by ±0.050 mm on both axes. For the four 6 mm heads the smallest outer-edge
margin is **0.700 mm** at the positive Y edge. The smallest neighbor gap is
**13.400 mm**. Increasing the head diameter to 8 mm gives 0.300 mm of modeled
overhang at that edge while the shank passage result is unchanged.

`static_holding.fastener_fit.head_envelope` reports each plate-edge and
neighbor margin, with adverse head centers in the unshifted tool YZ frame.
Zero margin represents tangency. The calculation assumes concentric head and
shank axes, parallel shanks and heads at a common elevation. It allows each
shank the full plate-bore float independently, so negative clearance identifies
a possible interference in this envelope. Mating flange bores may restrict the
installed centers. Plate translation carries its edges and hole pattern together.
Head height, washers, seating, torque-tool access and load capacity require
separate checks.

#### Add a washer at each fixture bore

One annular washer can be placed concentrically on each nominal through bore
on either block face. This example places four steel washers on the positive
X face of the drilled offset-grip fixture.

```sh
jq '.fixture_block.washers_x = {outer_diameter_m:.006, inner_diameter_m:.0032,
    thickness_m:.0008, density_kg_m3:7850, face:"+x"}' \
    /tmp/daedalus-flange-projection.json > /tmp/daedalus-washer-loads.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-washer-loads.json \
  | jq '.static_holding.fixture_block'
```

The four 6 × 3.2 × 0.8 mm washers add **0.508224 g**. The fixture assembly
weighs **95.980451 g** with its center at **(4.978329, −32.082533, 0) mm**.
The existing `fixture_nm` torque contribution uses this assembly mass and
center at every pose. The original drilled stock mass and center are retained
as `stock_mass_kg` and `stock_com_m`. The block's `volume_m3` remains the
net stock volume. The washer record gives unit volume, unit mass and total
hardware mass.

On the nominal plate face, the minimum washer-to-edge margin is **1.000 mm**,
the minimum washer-to-washer gap is **14.000 mm**, and each inner edge clears
its plate bore by **0.100 mm** radially. A negative seating margin flags a
layout for review. The mass calculation still includes every specified washer.
The model assumes flat faces, concentric nominal bores, uniform washer density
and zero axial gap. Fastener or washer float, clamp preload, bearing capacity
and head interference require separate checks.

#### Seating with lateral washer float

Add `"washer_seating_envelope":{"plate_max_diameter_m":0.0032,"min_shank_diameter_m":0.0027}`
to the fastener specification and use `--static-loads /tmp/daedalus-washer-loads.json`.
When a circular head envelope is also present, both checks use the same plate
and shank extrema. The washer ID and OD are the specified fixture dimensions.

For the four 6 mm OD washers with 3.2 mm ID, the 2.7 mm shank can move
0.250 mm radially in the 3.2 mm bore. The washer can move a further 0.250 mm
relative to the shank. With independent ±0.050 mm bore placement errors, the
minimum edge margin falls to **0.450 mm** and the nearest washer pair still
clears by **12.900 mm**. The inner edge can extend **0.500 mm over its own
bore** when the two offsets align. Full annular support therefore fails in
this envelope even though passage and outer-edge clearance pass.

Plate bore location error moves the opening and the washer together, so it
affects edge and neighbor checks but cancels in the own-bore support margin.
Allowing both full floats gives that margin as minimum shank diameter minus
maximum plate bore diameter. Enlarging the washer ID alone increases its
freedom to shift by the same radial amount gained at the inner edge. A centered
or positively located washer needs a different position model. The gravity
calculation continues to use nominal washer centers. The inner-edge result
does not measure supported area or predict clamped capacity.

#### Positively locate the washer against the actual bore

A locator that limits washer center displacement relative to the **actual
plate bore center** can restore full annular support. Specify its verified
radial bound in `washer_seating_envelope.max_washer_offset_from_bore_m`.
For the preceding example, use a 3.6 mm washer ID, retain the 6 mm OD and
3.2 mm maximum plate bore, and add a 0.100 mm locator bound.

```sh
jq '.fixture_block.washers_x.inner_diameter_m=.0036' /tmp/daedalus-washer-loads.json \
  > /tmp/daedalus-located-washer-loads.json
jq '.washer_seating_envelope={plate_max_diameter_m:.0032,min_shank_diameter_m:.0027,
    max_washer_offset_from_bore_m:.0001}' /tmp/daedalus-paired-bores.json \
  > /tmp/daedalus-located-washers.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-located-washer-loads.json \
  --fastener-fit /tmp/daedalus-located-washers.json \
  | jq '.static_holding.fastener_fit.washer_seating_envelope'
```

The free washer still gives **−0.500 mm** of inner support margin. The
`located_washer` result gives **+0.100 mm** at the opening, **+0.850 mm** at
the nearest plate edge and **+13.700 mm** between neighbors. Seating uses the
smaller of the locator bound and the free assembled float. The locator
moves with the actual bore, so bore position error is counted once at edges
and neighbors and cancels in the inner support calculation.

For insertion, the washer must already be in position before the shank enters.
The independent locator bound leaves **+0.200 mm** around the minimum 3.0 mm
plate bore and **+0.100 mm** around the maximum 3.2 mm bore. Containing the
minimum plate bore preserves every shank path admitted by the paired-bore
calculation. A negative containment margin leaves passage through all three
openings unresolved. The model takes the locator bound as supplied and does
not size the locator, credit its strength or include its mass.

#### Derive the washer location bound from a circular pocket

Set the pocket and washer OD limits to their finished diameters. Specify the
maximum **radial** distance from the pocket axis to the actual plate bore
axis. The following pocket fits the nominal 6 mm OD, 3.6 mm ID washer above.

```sh
jq '.washer_seating_envelope.pocket = {
    pocket_diameter_limits_m:[.00606,.00610], washer_outer_diameter_limits_m:[.00598,.00602],
    max_pocket_offset_from_bore_m:.00004}' /tmp/daedalus-located-washers.json \
    > /tmp/daedalus-pocket-washers.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-located-washer-loads.json \
  --fastener-fit /tmp/daedalus-pocket-washers.json \
  | jq '.static_holding.fastener_fit.washer_seating_envelope.pocket_washer'
```

A 6.06 mm pocket and 6.02 mm washer leave **0.020 mm radial assembly
clearance**. At the opposite limits the 5.98 mm washer can shift 0.060 mm in
the 6.10 mm pocket. Adding 0.040 mm of axis offset gives a **0.100 mm**
center bound and **0.100 mm** of full inner support margin. At 6.02 mm OD,
the pocket limits that washer's center offset to 0.080 mm. The resulting
edge margin is **0.860 mm** and the nearest neighbor gap is **13.720 mm**.
Each margin uses the center travel available to the washer diameter under
evaluation.

The pocket and directly specified locator are separate design alternatives.
If only some pocket/washer size combinations fit, the overall pocket result
fails and the clearance diagnostics apply to the insertable combinations.
With no fitting combination, seating geometry is unassessed. This projected
check assumes a circular pocket that constrains the washer at its outer
diameter and leaves a flat bearing face. Pocket depth, fillets, material
removal, press fit, and changes to assembly mass require separate modeling.

#### Include washer inner-diameter limits

Add `"washer_inner_diameter_limits_m":[0.0035,0.0037]` to the pocket object
in the preceding command. The nominal 3.6 mm ID remains the mass-model
dimension. The 3.5 mm minimum ID reduces the full-support margin from 0.100
to **0.050 mm**. Before shank insertion the same washer opening clears the
minimum 3.0 mm plate bore by **0.150 mm** and the maximum 3.2 mm bore by
**0.050 mm** at the pocket's full offset. The maximum 2.8 mm shank has
0.350 mm of radial clearance when centered in the smallest opening.

The maximum 3.7 mm ID allows the greatest lateral float. For the 6.06–6.10 mm
pocket the pocket wall still sets the outer travel, giving **0.860 mm edge
margin** and **13.720 mm neighbor margin**. A looser pocket can make these
margins sensitive to maximum ID. The report records the IDs and center
offsets used for inner support and outer sweep. If the washer range includes
IDs smaller than the minimum shank, the design fails and the seating
measurements apply only to insertable combinations. Independent ID and OD
limits must leave positive washer material at every size combination.

#### Check remaining pocket floor and installed washer height

Add the following `axial` object to the pocket specification. Depth is
measured inward from the chosen plate face. Washer projection is positive
outward and negative for a recessed washer, on either face.

```json
{
  "pocket_depth_limits_m": [0.00048, 0.00055],
  "washer_thickness_limits_m": [0.00076, 0.00084],
  "min_remaining_floor_m": 0.0093,
  "min_washer_projection_m": 0.00020
}
```

Repeat the pocket command and inspect `pocket_washer.axial`. On the 9.90 mm
plate the deepest pocket leaves **9.35 mm of floor**, or 0.05 mm above the
requirement. The thinnest washer in that pocket projects **0.21 mm**, or
0.01 mm above its requirement. The thickest washer in the shallowest pocket
projects **0.36 mm**. Requiring 0.22 mm of projection rejects this design
on axial geometry even though its radial checks pass.

Either minimum requirement may be omitted to measure the corresponding
dimension without a threshold. All specified depths must provide a pocket
sidewall and retain positive plate material beneath its annular seat. The
check assumes independent drawing limits, a flat pocket bottom and a fully
seated washer. It evaluates the floor thickness adjacent to the central bore.
Nominal fixture weight and washer centers still describe the surface-mounted
assembly. Pocket machining, altered gravity moments, floor strength and
preload require additional modeling.

#### Dimension the stack from the rear face of a toleranced plate

Add `"plate_thickness_limits_m":[0.0098,0.0100]` to the preceding `axial`
object. Keep the original 9.90 mm dimension in the fixture block as the
nominal mass-model thickness. Across these stock limits the floor ranges from
**9.25 to 9.52 mm**. The 9.30 mm floor requirement fails by **0.05 mm** at
9.80 mm plate thickness and 0.55 mm pocket depth. The front-face projection
range remains 0.21 to 0.36 mm.

A dimension from the opposite plate face includes thickness variation.
The washer top lies **10.01 to 10.36 mm** from that rear datum, measured
toward the mounting face. Each limit combines the corresponding floor and
washer thickness at the same corner of the tolerance box. The result applies
to flat, parallel faces with independent dimensional limits on either mounting
side. Omitting the plate limits uses nominal thickness for both endpoints.

#### Bolt engagement and blind-hole bottom clearance

A fully threaded bolt seated on the washer can be screened from the same
stack dimensions. The washer supports the underside of the bolt head. The
entrance to the tapped member is flush with the rear plate face. Add this
`bolt` object inside `pocket.axial` and read the separate `axial.bolt` result.

```json
{
  "underhead_length_limits_m": [0.0159, 0.0161],
  "usable_thread_start_m": 0.0005,
  "usable_thread_end_m": 0.0058,
  "blind_hole_depth_m": 0.0065,
  "tip_thread_runout_m": 0.0004,
  "min_engagement_m": 0.0045,
  "min_bottom_clearance_m": 0.0004
}
```

With a 10.01–10.36 mm rear-datum stack, the tip reaches **5.54–6.09 mm**
past the tapped-member entrance. Excluding the first 0.50 mm of the female
thread and the last 0.40 mm at the bolt tip leaves **4.64–5.19 mm** of usable
axial thread overlap. The shortest bolt and tallest stack govern the minimum
overlap. The longest bolt and shortest stack leave **0.41 mm** to the blind
bottom, only **0.01 mm** above the requirement. Reducing effective bottom
depth to 6.00 mm yields **0.09 mm of tip interference** at the intended
seated position. The stack and bolt verdicts are reported independently.

Use effective depths for the chosen bolt tip, drill bottom and thread finish.
The optional tip runout defaults to zero. This geometric calculation assumes
compatible, coaxial threads extending from under the head to the specified
tip runout, a head seated flat on the washer, and no gap between members. It
does not evaluate pitch compatibility, a partially threaded shoulder, preload,
thread stripping or vibration resistance. Bolt measurements describe the
intended seated pose even when bottoming would prevent seating.

#### Size bolt length for drawing limits on the tapped member

Inside `axial.bolt`, add `usable_thread_start_limits_m: [0.00045, 0.00055]`,
`usable_thread_end_limits_m: [0.0057, 0.0059]` and
`blind_hole_depth_limits_m: [0.0064, 0.0066]` to the preceding example.
Each pair can replace its scalar dimension or enclose a supplied nominal
value. These are independent effective depths measured inward from the same
tapped-member entrance.

The 15.90–16.10 mm bolt range now gives at least **4.59 mm of usable overlap**
but only **0.31 mm bottom clearance**, short of the 0.40 mm requirement.
The output `feasible_underhead_length_range_m` is **15.81–16.01 mm**.
Rerunning the command with that pair as `underhead_length_limits_m` meets
both requirements at equality. A purchased bolt's entire underhead length
tolerance must lie in this interval.

For positive required overlap, the lower length bound adds maximum stack,
latest usable thread start, required overlap and tip runout. The upper bound
adds minimum stack to shallowest bottom depth and subtracts required clearance.
If the shortest usable female thread span cannot supply the requested
overlap, changing bolt length cannot recover the design. `sizing_status`
distinguishes that case from conflicting length bounds. Zero requested overlap
provides no engagement guarantee. If the returned lower bound is zero, only
positive bolt lengths are admissible.

#### Can the blind hole be drilled deeper?

Add `rear_wall` to the toleranced bolt specification. The tapped member is
separate from the fixture plate. Measure its thickness from the tapped
entrance to the rear surface along the hole axis. Specify how far the drill
apex extends past the effective bottom used for bolt-tip clearance.

```json
{
  "member_thickness_limits_m": [0.0091, 0.0093],
  "drill_point_extension_limits_m": [0.0008, 0.0009],
  "min_remaining_wall_m": 0.0015
}
```

The preceding 6.4–6.6 mm effective depth leaves **1.60–2.10 mm** of
material beneath the apex. The wall requirement leaves 0.10 mm available
for a deeper cut, while the original bolt needs at least 0.09 mm more bottom
clearance. The admissible increase is **0.09–0.10 mm**, applied equally to
both effective depth limits. Replaying 6.49–6.69 mm gives the required
0.40 mm bottom gap. Replaying 6.50–6.70 mm leaves exactly 1.50 mm of wall.
A larger increase violates the wall requirement.

The proposed adjustment retains the same depth tolerance width, drill-point
extension and usable female thread interval. A thread-engagement deficit
therefore remains even if the deeper hole clears the tip. A nonpositive
remaining wall denotes breakthrough. When the wall check fails, the result
retains the bolt-only sizing evidence separately. This axial material
thickness is a geometric check. Strength, breakthrough near side features
and the effects of tool geometry on usable tapping depth require separate
evidence.

#### Include installed bolt masses in static payload capacity

Supply `bolt_hardware` in the static loads file. Each entry has a unique
name, an installed mass in kg, and a tool-frame center of mass in metres.
Use the mass of the drilled fixture and washers **before adding these bolts**.
The following example reuses the pocket-corrected fixture mass and center in
the saved depth study and adds four illustrative 1 g bolt point masses.

```sh
d=docs/physical_ai
jq --slurpfile fixture "$d/offset-grip-pocket-depth.json" '
  .fixture_mass_kg=($fixture[0].assembly_g/1000) | .fixture_com_m=$fixture[0].com_m
  | .bolt_hardware=([[-.014,-.010],[-.014,.010],[.014,-.010],[.014,.010]]
    | to_entries | map({name:("B"+(.key|tostring)),mass_kg:.001,com_m:([.004]+.value)}))
' "$d/offset-grip-static-loads.json" > /tmp/daedalus-bolt-masses.json
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-bolt-masses.json \
  --size-static-payload | jq '.static_holding | {bolt_hardware,capacity:.payload_capacity.peak.maximum_payload_kg}'
```

The four masses add **4.000 g** centered at **(4, 0, 0) mm**. At extension
their shoulder holding contribution is **+0.023850 N·m**, alongside
**+0.599064 N·m** from the pocket-corrected fixture. Across the supplied poses
the calculated peak-holding workpiece capacity is **21.288310 kg**. Read each
pose's `bolt_holding_nm` for the individual signed joint moments and the joint
row's `components_nm.bolts_nm` for their sum. The same gravity moments enter
the continuous holding proxy and payload-center sizing. Enter measured or CAD
mass properties for an actual design. The bolt engagement geometry supplies
no mass estimate, and this static calculation excludes rotational inertia.

#### Weigh a cable route fixed to the tool

Specify each route as tool-frame XYZ points in metres and uniform linear
density in kg/m. Segments between successive points are straight. This
illustrative sensor cable follows the tool for 80 mm along X and turns for
30 mm along Y. It is added to the preceding fixture and bolt load case.

```sh
jq '.cable_routes=[{name:"sensor",linear_density_kg_m:.080,
    points_m:[[0,0,0],[.08,0,0],[.08,.03,0]]}]' /tmp/daedalus-bolt-masses.json \
    > /tmp/daedalus-cable-loads.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-cable-loads.json \
  --size-static-payload | jq '.static_holding|{cable_routes,capacity:.payload_capacity.peak.maximum_payload_kg}'
```

At 80 g/m, the 110 mm route weighs **8.800 g**. Its mass center lies at
**(50.909, 4.091, 0) mm**. Segment masses act at their midpoints under
uniform gravity. At full extension the cable adds **0.056518 N·m** of
shoulder holding torque. Across the sampled poses the peak workpiece capacity
is **21.287720 kg**. The report includes each route's signed joint torques
and each joint's aggregate `cables_nm` contribution. All route vertices must
move rigidly with the tool. Gravity from cable runs on upstream links,
slack, sag, connector masses, and tension across joints need separate inputs
or models.

#### Check a tool-fixed route against a box

Add `cable_clearance` to the static loads file. Select each assessed route
by name and specify its outer radius and minimum surface gap. Each obstacle
is a solid box aligned with tool XYZ. The following clamp has 10 mm sides.

```sh
jq '.cable_clearance={routes:{sensor:{radius_m:.002,min_clearance_m:.003}},
    obstacles:[{name:"clamp",center_m:[.04,.01,0],dimensions_m:[.01,.01,.01]}]}' \
    /tmp/daedalus-cable-loads.json > /tmp/daedalus-cable-clearance.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-cable-clearance.json \
  | jq '.static_holding.cable_clearance'
```

On the 80 mm X segment, the first closest point is (35, 0, 0) mm. The box
face at (35, 5, 0) mm leaves **3 mm clearance** after subtracting the 2 mm
cable radius, exactly the specified minimum. Moving the box 1 mm toward the
route leaves only 2 mm. The checker partitions each segment at box-face
crossings and minimizes squared point-to-box distance on each interval,
including interior closest points on oblique segments.

The witness includes segment index, parameter and both tool-frame points.
A cable is modeled as a union of straight, constant-radius capsules. Negative
surface clearance indicates overlap. When the centerline enters a box its
distance to the solid is zero. This signed clearance is not a penetration-depth
measurement. The independent gravity verdict and route geometry stay unchanged.

#### Trim a cable corner to its circular bend radius

Add `"bend_radii_m":[0.010]` to the 80 mm × 30 mm sensor route above.
Supply one radius for each interior vertex, using zero to retain a sharp
corner. The 10 mm quarter-turn consumes 10 mm of each adjacent straight
and adds **15.707963 mm** of arc. The routed length is **105.707963 mm**,
mass **8.456637 g**, and center **(49.660946, 4.323985, 0) mm**. Gravity
uses the centroid of uniform mass integrated around the circular arc.
The segment report records tangent endpoints, trim, sweep and length.
On a shared straight the two neighboring trims must fit together. A
positive-radius reversal cannot be constructed from these tangent fillets.

For a rounded route, `cable_clearance` reports lower and upper bounds on the
centerline-to-box distance. Circular pieces are subdivided into chords
sweeping at most π/32 each. Subtracting the maximum chord-to-arc deviation
from a chord's box distance gives a conservative lower bound. A point on the
actual arc gives a witness and an upper bound. Numerical padding is included.
A `clear` result meets the requested margin throughout the route. A
`violation` has a point below the requested clearance. An `inconclusive`
result can occur at tangency. On the previous clamp example the 3 mm nominal
threshold is inconclusive, while 2.9 mm is clear. All points and boxes must
remain rigidly fixed to the tool.

#### Cable installation displacement relative to fixed boxes

Inside `cable_clearance.routes.sensor`, set
`"translation_limits_m":[[-0.0005,-0.001,-0.0002],[0.0005,0.001,0.0002]]`
and repeat the cable clearance command. The two vectors are inclusive lower
and upper bounds on a **single rigid translation** in tool XYZ. They may be
asymmetric. The static gravity calculation keeps the specified nominal route.

On the straight 80 mm sensor run, the 3 mm nominal surface gap passes. An
allowed shift of **(+0.5, +1.0, 0) mm** brings the cable center to (35, 1, 0)
mm at a box face point (35, 5, 0) mm, leaving only **2 mm surface clearance**.
The result fails the 3 mm requirement by 1 mm. Read `nominal_passes` and
`installation_passes` separately. The top-level verdict covers the specified
installation bounds, using nominal geometry for any routes with no bounds.

For a fixed box [L,H] and translation interval [A,B], the union of boxes
seen by the unshifted route is [L−B,H−A]. This covers interior translations
that a test of only the eight extreme offsets can miss. Rounded routes retain
the chord-deviation clearance bounds. The installed witness identifies an
allowed translation, a physical cable point and a point on the original box.
Different route/box pairs may reach their minimum at different translations.
This check excludes cable rotation, deformation and independent vertex motion.

#### Verify connector exit direction, straight lead and endpoint location

Add `endpoints` under the route's clearance requirements. Connector axes
point **from the connector into the cable**. On the sensor route with its
10 mm quarter-turn, the start axis is +X and the end axis is −Y.

```json
{
  "start":{"axis_tool":[1,0,0],"max_angle_rad":0,"min_straight_lead_m":0.070,
           "connector_point_m":[0,0,0],"max_displacement_m":0.001},
  "end":{"axis_tool":[0,-1,0],"max_angle_rad":0,"min_straight_lead_m":0.020}
}
```

The recorded leads are **70 mm at the start and 20 mm at the end**, with
zero angular error. Forward collinear waypoints count as one continuous
lead. A rounded turn consumes its tangent trim. A bend that begins directly
at the connector has zero straight lead even if its initial tangent aligns.

With the preceding ±0.5, ±1.0 and ±0.2 mm translation limits, the start can
move **1.135782 mm** from its fixed connector, exceeding the 1 mm allowance.
The common translation preserves tangent and lead length. The displacement
witness uses one allowed shift and remains separate from obstacle witnesses.
Either endpoint may be checked independently. Use an empty obstacle list
for connector-only checks, which do not require cable radius or box clearance.
This test measures routing geometry, not connector retention or cable strain.

#### Apply a connector pull to the tool

Add `external_point_forces` to the static loads. By default both `point_m` and
`force_n` are expressed in tool coordinates. The force is exerted **by
the environment on the tool**. The joint holding demand opposes that load.

```sh
jq '.external_point_forces=[{name:"strain_relief",point_m:[.08,.03,.02],force_n:[0,-1,0]}]' \
  /tmp/daedalus-cable-loads.json > /tmp/daedalus-connector-point.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-connector-point.json \
  --size-static-payload | jq '.static_holding | {reactions:.poses.extended.external_force_holding_nm,
    capacity:.payload_capacity.peak.maximum_payload_kg}'
```

The illustrative 1 N pull requires **+0.684 N·m** at the extended shoulder
and **+0.579825 N·m** in the folded pose. At the tilted pose it adds
**−0.020 N·m** to the governing tool-roll holding torque. The peak workpiece
capacity falls from **21.287720 to 21.242584 kg** across the sampled poses.
The model transforms both the application point and direction at each pose
and evaluates the signed holding reaction with the point Jacobian. Each pose
records the applied world coordinates and each named force's signed joint
reactions. The combined component enters the holding and payload capacity
checks. This is a prescribed static force that rotates with the tool. Cable
tension must be supplied independently of route geometry.

#### Hold the applied force direction fixed in the world

Set `force_frame` on each force to `world` for a laboratory-frame load.
Omitting the field or setting it to `tool` rotates the vector with the tool.
The application point always uses tool coordinates and follows the flange.
For a direct comparison, repeat the preceding command after changing only
the force frame.

```sh
jq '.external_point_forces[0].force_frame="world"' /tmp/daedalus-connector-point.json \
  > /tmp/daedalus-world-pull.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-world-pull.json \
  --size-static-payload | jq '.static_holding | {tilted:.poses.tilted.external_forces_world,
    capacity:.payload_capacity.peak.maximum_payload_kg}'
```

Both 1 N loads produce **+0.684 N·m** at the extended shoulder. In the
tilted pose, holding −Y fixed in the world increases the shoulder contribution
from **+0.427746 to +0.645151 N·m** and changes the tool-roll contribution
from **−0.020000 to −0.035571 N·m**. The peak workpiece capacity over the
same pose set changes from **21.242584 to 21.207444 kg**. A world-frame force
of mass times gravity at a tool point gives the same static holding moment as
that point mass. Choose one representation for a given physical load.

#### Attach a tension-only spring to a fixed world anchor

Add a tether to the preceding cable load case and rerun the static capacity
command. The point is in tool coordinates and the anchor in world coordinates.

```sh
jq '.spring_tethers=[{name:"return",point_m:[.08,.03,.02],anchor_world_m:[.684,.08,.02],
    rest_length_m:.08,stiffness_n_m:50}]' /tmp/daedalus-cable-loads.json > /tmp/daedalus-tether.json
```

The attachment lies 100 mm from the anchor at extension. The 80 mm rest
length and 50 N/m stiffness produce **1.000 N** toward the anchor and
**+0.684 N·m** of shoulder holding torque. The folded pose develops
**2.095694 N**. Across the supplied poses the peak holding constraints admit
no common payload mass for this tether. Each pose reports length, slack,
extension, force and signed joint reactions under `spring_tethers`.
At or below rest length the force is zero. The calculation assumes a direct
line between endpoints, a fixed pose, and a massless linear spring. It
excludes pretension, pulleys, damping, travel stops and structural deflection.

#### Screen the spring's allowable tension and extension

Add `"max_tension_n":2.0` and `"max_extension_m":0.040` to the preceding
tether and rerun the static load case. Either limit may be supplied alone.
Each pose reports demand, maximum, signed margin and pass status. The
`static_holding.spring_tether_limits` summary identifies the governing
sampled poses for each specified limit, including exact ties.

At extension the demand is 1.000 N and 20.000 mm. In the tilted pose it
reaches **13.459885 N** and **269.197705 mm**, exceeding the supplied limits
by **11.459885 N** and **229.197705 mm**. The spring verdict is separate
from joint holding and payload sizing. At a fixed pose the modeled tether
geometry stays constant as workpiece mass varies. Unrated tethers are listed
explicitly, and the overall design-limit verdict is null when no limits were
specified. These results cover the supplied poses only.

#### Check a sampled path between named poses

Add `"spring_tether_path":{"waypoints":["extended","folded","tilted"],"intervals_per_segment":20}`
to the preceding static load file. Each joint angle is interpolated linearly
between the named poses. Shared segment endpoints are evaluated once. The
example evaluates **41 configurations**. Its greatest sampled return-spring
tension is **13.459885 N** at the tilted endpoint of the second segment.
The record includes the path fraction, joint angles, world attachment point,
extension, tension and signed margins at that sample.

Read `static_holding.spring_tether_path.all_limits_pass` separately from the
named-pose verdict. A run with one interval per segment checks only the
waypoints. Finer grids can expose an interior overload. A passing sample
set provides no bound between sampled configurations. The path check sizes
neither actuator torque nor payload between the original named poses.

#### Sum signed tether moments along the sampled path

Read `spring_tether_path.peak_holding_by_joint` in the preceding path
report. At each joint configuration the solver projects every tether's
moment about each joint axis, sums the signed holding reactions and then
compares magnitudes across samples. Each joint retains its governing
configuration and the individual signed contributions there. Opposing
pulls can cancel. Equal absolute peaks retain the first sampled witness.

In the 41-point offset-grip run the return spring's shoulder contribution
peaks at **+1.955862 N·m** at the tilted endpoint. This field measures the
sampled tether contribution. Arm weight, other external loads, acceleration
and actuator ratings need their own checks.

#### Screen total static holding torque between named poses

Add `"static_holding_path":{"waypoints":["extended","folded","tilted"],"intervals_per_segment":4}`
to the spring-limit example. The nine sampled positions include the shared
folded waypoint once. Every sample runs the same holding model as an explicit
pose, including the moving drive housings, arm links, fixture, tool, workpiece,
bolts, cables, prescribed forces and any spring tethers.

The shoulder reaches **+141.776557 N·m** three quarters of the way from
folded to tilted, using 70.89% of its 200 N·m peak output limit. Other axes
can govern the overall verdict. Read `static_holding_path.by_joint` for
the peak and continuous-proxy witnesses, signed component breakdowns,
governing limits and remaining torque margins. A missing continuous rating
is reported as null. A known continuous failure still fails the overall
proxy check. This calculation holds each sampled pose at rest. The original
payload interval remains scoped to its named poses. Continuous path extrema,
accelerating loads and motor temperature require separate analysis.

#### Allow a box of workpiece center locations at each path sample

Add `"payload_com_tolerance_m":[0.002,0.001,0.001]` inside the preceding
`static_holding_path` specification. These are symmetric tool-frame XYZ
half widths about the nominal workpiece center. Mass remains fixed.
`placement_tolerance.by_joint` gives the signed torque, adverse center,
margin and path location for each joint and rating. The nominal records
remain available directly under `by_joint`.

For the 20.61 kg workpiece the sampled shoulder peak rises from **141.776557
to 142.216873 N·m** at the same 75% point on the folded-to-tilted segment.
The governing center is **(12, 62, 1) mm** with **57.783127 N·m** of peak
rating remaining. At a fixed pose each signed workpiece gravity torque is
affine in the three center coordinates. The extremum over the entire
placement box is therefore attained at a corner, chosen from the torque
gradient and the sign of the total nominal demand. Different joints may
govern at different corners. Only the specified path samples are assessed.

#### Size workpiece mass over the full sampled path

Set `"size_payload":true` inside `static_holding_path`. The reported
`payload_capacity.peak` and `payload_capacity.continuous_proxy` intervals
intersect all joint rating constraints at all sampled sites. The optional
`payload_com_tolerance_m` applies over the entire mass interval. For each
joint and pose, fixed hardware and external loads contribute a signed torque
bias. Workpiece gravity contributes a torque proportional to mass. The two
extreme signed slopes over the center box suffice for nonnegative mass.
Opposing bias and gravity can impose a positive minimum admissible mass.

For the nine-site example above, removing the spring tether while retaining
the fixture, bolts, cable, and ±(2, 1, 1) mm center tolerance gives **0 to
20.644338 kg** at peak and **0 to 11.780615 kg** under the continuous
holding proxy. Both upper bounds are set by tool roll at the tilted endpoint
with center **(8, 62, 1) mm**. With the example spring installed both
intervals are empty. Inspect the lower and upper witnesses, constant
overloads and missing ratings to diagnose the result. The workpiece mass
entered for the fixed-load screen remains unchanged. No command-line mass
sizing flag is needed for this path-specific option.

#### Impose a linear acceleration load on the workpiece

Set `"payload_linear_acceleration_world_m_s2":[0,2,0]` in the static load
specification to apply a prescribed +Y acceleration of 2 m/s² to the workpiece.
At its center of mass, effective loading is mass times gravity minus mass times
acceleration. The holding reaction adds the signed term `Jᵀ m a`. Per-pose
joint rows retain the total workpiece component and provide a separate
`workpiece_breakdown_nm` for gravity and acceleration.

For the nine-site, spring-free example with 20.61 kg and the same center
tolerance, the extended shoulder's workpiece gravity contribution is
**124.098645 N·m** and the acceleration adds **25.309080 N·m**. Peak path
capacity falls from **20.644338 to 17.147269 kg** and the continuous holding
proxy from **11.780615 to 9.785025 kg**. The applied acceleration is constant
in world coordinates at every assessed pose, with no change to tool, fixture,
housing or cable gravity. This equivalent point-load calculation excludes link
and rotor dynamics, payload rotational inertia and trajectory-derived
accelerations. Do not also enter the same inertial force as an external load.

#### Derive workpiece acceleration from a timed joint path

Inside `static_holding_path`, set `"segment_durations_s":[2,3]` for
extended → folded → tilted. Remove any prescribed payload acceleration
and use a fixed payload center. Each segment follows a rest-to-rest quintic
in joint space with zero endpoint velocity and acceleration. Samples are
uniformly spaced in **time**. At each sample the model propagates angular
velocity and acceleration down the serial chain to the actual tool-local
workpiece center, including offset-dependent centripetal terms.

For the spring-free example with four intervals per segment the shoulder's
largest sampled demand is **139.782485 N·m** at **3.5 s**, when the workpiece
acceleration is **(−0.268637, 0.029305, −0.114436) m/s²** in world axes.
Across the nine sampled sites the peak-rating payload ceiling is
**13.213459 kg**. Governing torque and mass-limit witnesses retain the time
and acceleration vector for a prescribed-load replay. One interval per
segment samples only stationary endpoints. Denser sampling is needed to
resolve interior peaks. Forces from link and rotor acceleration remain
outside this workpiece-only load case. A nonzero center-tolerance box would
change both acceleration and moment arm and requires a separate model.

#### Check exact shaft speed and size each segment duration

When `segment_durations_s` is supplied, `static_holding_path.speed_ratings`
compares output speed against BOM `output_speed_rating_rad_s` and ideal
motor shaft speed against `motor_max_speed_rad_s` at the recorded reduction
ratio. The rest-to-rest quintic reaches a peak signed speed of
`15 Δq / (8 T)` halfway through each segment, regardless of the sampling
grid. Each segment reports the governing joint and side, minimum travel
time, signed peak speed and remaining speed margin.

The 2 s extended-to-folded move requires at least **1.193182 s**. The 3 s
folded-to-tilted move requires **1.875000 s**. Both bounds come from the
elbow motor shaft. These times are speed-only limits. Changing a duration
requires recomputing payload acceleration and torque. Missing speed ratings
leave the full duration bound unassessed. A known overload still fails its
speed check. A zero rating on a moving shaft precludes any finite travel
time. Peak motor speed here is a kinematic result without a loaded motor
torque-speed curve.

#### Separate sampled motor rotor torque from gearbox output load

Supply shaft inertia in kg·m² for each axis to assess. This example uses an
illustrative 0.018 kg·m² elbow rotor to exercise the motor rating.

```sh
d=docs/physical_ai
jq '.static_holding_path={waypoints:["extended","folded","tilted"],
  intervals_per_segment:4,segment_durations_s:[2,3],
  motor_rotor_inertia_kg_m2:{j3_elbow:0.018}}' "$d/offset-grip-static-loads.json" \
  > /tmp/daedalus-elbow-rotor.json
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-elbow-rotor.json \
  | jq '.static_holding.static_holding_path.rotor_torque'
```

With a positive ideal reduction ratio `N`, joint acceleration `α` produces
motor torque `J N α`. The motor shaft supplies this plus the signed modeled
output load divided by `N`. At 1.5 s the elbow requests **3.409807 N·m**,
including **1.771875 N·m** of rotor torque, exceeding its 3.2 N·m peak
rating. The gearbox transmits the downstream load alone. Its largest sampled
demand is **92.281752 N·m** at 3.5 s against 145 N·m. The report includes
`J N² α` as an output-equivalent inertia term for comparison.

These witnesses cover the supplied time samples and named rotors. The load
model includes workpiece linear inertia and configured holding loads. The
shaft calculation assumes ideal power transfer and constant peak rating.
Link inertia, motor torque-speed behavior, losses and upstream moving-motor
coupling require separate checks. The path's payload-capacity results
continue to use the blocked-transfer holding model.

#### Check operating torque against the motor curve at each timed sample

The Elbow Flex 50 catalog entry supplies its primary torque curve and a
running efficiency of 0.9. The example explicitly assumes equal driving
and braking ratings and uses the specified input inertia as shaft inertia.

```sh
d=docs/physical_ai
jq --slurpfile catalog "$d/offset-grip-cost.json" '
  ($catalog[0].axes.j3_elbow.drives[] | select(.name=="Elbow Flex 50")) as $m |
  .static_holding_path={
    waypoints:["extended","folded","tilted"],intervals_per_segment:4,
    segment_durations_s:[2,3],motor_rotor_inertia_kg_m2:{j3_elbow:$m.input_inertia_kg_m2},
    motor_running_envelopes:{j3_elbow:($m | {motor_running_curve,
      running_transfer_efficiency,motor_braking_curve:.motor_running_curve})}}' \
  "$d/offset-grip-static-loads.json" > /tmp/daedalus-elbow-running.json
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-elbow-running.json \
  | jq '.static_holding.static_holding_path.rotor_torque.running_envelopes'
```

At 3.5 s the motor drives at **68.75 rad/s** and requires **2.050706 N·m**.
Linear interpolation between catalog knots gives **2.800000 N·m** available.
This is the smallest sampled curve margin, **0.749294 N·m**.

Positive gearbox output power uses the running efficiency to divide load
torque reflected to the shaft. Negative output power multiplies the
reflected load by `backdrive_transfer_efficiency`, which defaults to the
specified running efficiency. Stationary holding uses the BOM blocked
transfer factor. Rotor torque is added on the shaft side. The sign of
the *total* shaft power selects the driving or braking curve, so rotor
acceleration can change the active curve. Stationary samples use the
primary curve at zero speed. Removing the braking curve leaves braking
samples unassessed. Speeds outside the supplied knots fail coverage.
`worst_covered` retains the smallest known curve margin when the assessment
has gaps. Shaft peak torque, ideal rotor torque and gearbox output each
retain their separate checks. These results describe the supplied samples
and load model. No electrical recovery or thermal capacity is inferred.

#### Compare sampled shaft RMS torque with the continuous motor rating

The same Elbow Flex 50 example has a **1.836686 N·m** time-weighted RMS
shaft demand. It exceeds the BOM continuous rating of **1.565 N·m** by
**0.271686 N·m**, even though the sampled torque-speed checks pass.
Read the RMS report from the preceding command with
`jq '.static_holding.static_holding_path.rotor_torque.running_envelopes.by_joint.j3_elbow.rms'`.

The calculation squares the signed, efficiency-adjusted motor torque
including rotor inertia, integrates by the trapezoidal rule, divides by
elapsed time and takes the square root. The two moves contribute according
to their actual 2 s and 3 s durations. The example integrates
16.867084 (N·m)²·s over 5 s. Refining the time grid can change this estimate.
A missing torque-speed curve still allows a shaft-demand estimate. A missing
continuous torque rating leaves the RMS verdict unassessed. This comparison
covers the specified moves without additional dwell. Motor temperature also
depends on cooling, speed, repetition and initial thermal conditions.

#### Include loaded holds at repeated waypoints

Set `waypoint_dwell_s` to one nonnegative time per visit, including the first
and last waypoint. For the preceding Elbow Flex 50 load case, retain the
2 s and 3 s segment durations and use a return move to extension.

```sh
jq '.static_holding_path.waypoints=["extended","folded","extended"] |
    .static_holding_path.waypoint_dwell_s=[0.5,1,2]' \
    /tmp/daedalus-elbow-running.json > /tmp/daedalus-elbow-holds.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-elbow-holds.json \
  | jq '.static_holding.static_holding_path.rotor_torque.running_envelopes.by_joint.j3_elbow.rms'
```

The elbow holds **2.040064 N·m** at extension and **1.747775 N·m** when
folded. Over 8.5 s, motion contributes 16.652039 (N·m)²·s and stationary
holds contribute 13.459375 (N·m)²·s. The combined RMS is **1.882158 N·m**
against the 1.565 N·m continuous rating. At each stop the model retains
the applied loads and uses the BOM blocked torque transfer factor. The
initial and final extension holds last 0.5 s and 2 s respectively. Witness
times include preceding holds. The dwell ledger records arrival and
departure for each visit.

#### Release the workpiece before the return stroke

A single release at an intermediate waypoint removes the workpiece mass
while retaining the tool, fixture, housing and other prescribed loads.
Specify the visit by index. Assign its dwell through the two release fields.

```sh
jq '.static_holding_path.waypoint_dwell_s=[0.5,0,2] |
    .static_holding_path.payload_release={waypoint_index:1,
      pre_release_dwell_s:0.6,post_release_dwell_s:0.4}' \
    /tmp/daedalus-elbow-holds.json > /tmp/daedalus-elbow-release.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-elbow-release.json \
  | jq '.static_holding.static_holding_path |
      {payload_release,rms:.rotor_torque.running_envelopes.by_joint.j3_elbow.rms}'
```

The 20.61 kg workpiece arrives folded at 2.5 s. A stationary handoff at
3.1 s reduces elbow holding torque from **1.747775 to 0.121058 N·m**.
The return starts at 3.5 s. RMS torque over the 8.5 s schedule falls to
**1.058384 N·m**, giving 0.506616 N·m headroom against the 1.565 N·m
continuous rating. Both one-sided torque values at handoff participate in
the peak checks. Motion integration restarts from the released torque.
The handoff assumes instantaneous load transfer at rest and excludes impact
and grasp forces. Path payload sizing requires a fixed workpiece throughout
and must be disabled for a release schedule.

#### Model an empty approach followed by pickup, transfer and release

A `payload_pickup` visit preceding the release starts the schedule empty.
At pickup the arm assumes the configured workpiece mass and tool-local
center. Both transitions take place at rest. Each uses its own before and
after holds. The tool, fixture and other configured loads remain attached.

```sh
jq '.static_holding_path |= (
    .waypoints=["tilted","extended","folded","tilted"] |
    .segment_durations_s=[2,2,3] | .waypoint_dwell_s=[0,0,0,0] |
    .payload_pickup={waypoint_index:1,pre_pickup_dwell_s:0.2,post_pickup_dwell_s:0.3} |
    .payload_release.waypoint_index=2)' /tmp/daedalus-elbow-release.json \
    > /tmp/daedalus-elbow-pickup.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-elbow-pickup.json \
  | jq '.static_holding.static_holding_path |
      {payload_pickup,payload_release,rms:.rotor_torque.running_envelopes.by_joint.j3_elbow.rms}'
```

The 20.61 kg pickup at 2.2 s raises elbow holding torque from **0.149339
to 2.040064 N·m**. Release at 5.1 s lowers it from **1.747775 to
0.121058 N·m**. Across the 8.5 s schedule the sampled RMS is **1.010641
N·m**, leaving **0.554359 N·m** relative to the continuous rating. Both
sides of each transfer enter the peak checks and each hold contributes
at its own load state. The model assumes the workpiece is supported
externally before pickup and after release. Grasp transients require a
separate contact model.

#### Size parallel-jaw preload for the workpiece transfer

Add `parallel_jaw_grasp` to the timed pickup schedule. Specify the closing
axis in tool coordinates, a coefficient of static friction at each contact
and, optionally, the available mean normal preload per jaw. The values
below are illustrative design inputs.

```sh
jq '.static_holding_path.parallel_jaw_grasp={jaw_normal_tool:[0,1,0],
  friction_coefficient:0.4,preload_per_jaw_n:300}' \
  /tmp/daedalus-elbow-pickup.json > /tmp/daedalus-jaw.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-jaw.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp'
```

The gripper supplies the resultant force `m(a − g)` at the workpiece
center. Let `D` be its signed projection onto the jaw normal and `T`
the magnitude of its tangential component. Equal tangential sharing assigns
`T/2` to each jaw. At mean preload `P` the opposing compressive reactions
are `P + D/2` and `P − D/2`. The smaller reaction controls Coulomb slip,
giving a required mean preload of `|D|/2 + T/(2 μ)` per jaw.

Across five loaded samples, peak demand is **106.909374 N per jaw** at
4.0 s. The signed normal component is +203.143746 N and the tangential
component is 4.270001 N. With 300 N mean preload the two modeled normal
forces are 401.571873 N and 198.428127 N. Both the loaded pickup hold and
loaded release hold enter the check. An empty schedule has no grasp verdict.
This force balance assumes two opposing parallel contacts, equal friction
and equal tangential sharing. It excludes contact moments, workpiece rotation
resistance, finger compliance, actuator force limits and handoff transients.

#### Resolve contact forces for an eccentric workpiece center

Specify two opposing point contacts by their tool-frame midpoint and
spacing along the jaw normal. The following example uses an 80 mm span
and moves the midpoint 20 mm along tool Z.

```sh
jq '.static_holding_path.parallel_jaw_grasp +=
    {contact_spacing_m:0.08,contact_midpoint_tool_m:[0,0,0.02]}' \
    /tmp/daedalus-jaw.json > /tmp/daedalus-contact-eccentric.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-contact-eccentric.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp |
      {friction_passes,moment_passes,passes,worst_demand,worst_torsion}'
```

At each loaded sample the resultant force at the payload center requires
a moment about the contact midpoint. The two tangential forces sum to
the resultant tangential force. Their difference balances the moment
perpendicular to the contact line. The plus-normal jaw acts from the
negative end of the line. The minus-normal jaw acts from the positive end.
Each tangential force must fit its own Coulomb friction limit with the
available compressive reaction at that contact.

For the 20.61 kg transfer, the friction calculation requires **248.081541
N per jaw** at 3.5 s. The supplied 300 N passes that check. At 4.0 s the
resultant force requires **−0.085400 N·m** about the contact line, which
ideal point contacts cannot transmit. The overall grasp therefore fails.
The axial moment check allows only floating-point roundoff proportional to
the force and lever length. Payload rotational inertia and any frictional
torsion capacity from finite contact patches require separate models.

#### Size a circular pad for combined sliding and twisting loads

A finite circular contact patch can carry torque about its normal. Set
`soft_finger_pad_radius_m` to the effective contact radius on **each**
jaw. The calculation uses the specified contact midpoint, spacing and
mean preload. It assumes Coulomb friction and uniform normal pressure
over two fully engaged disks.

```sh
jq '.static_holding_path.parallel_jaw_grasp.soft_finger_pad_radius_m=0.002' \
    /tmp/daedalus-contact-eccentric.json > /tmp/daedalus-finite-pad.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-finite-pad.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp |
      {point_contact_passes:.passes,pads:.soft_finger_pad}'
```

Integrating circumferential friction over a uniform-pressure disk gives
a pure twisting capacity of `2 μ N R / 3`. Each pad first allocates a
uniform tangential traction for its required shear force. The remaining
friction budget supports a circumferential traction, which adds a pure
couple without changing the net force. This conservative allocation gives
the pair a torsion capacity of `(2 R / 3) Σ (μ Nᵢ − |Tᵢ|)` when each pad
has a nonnegative residual. A larger radius cannot repair a normal or
tangential force overload at fixed preload.

The 20.61 kg eccentric transfer requires a common effective contact
radius of **0.992032 mm** rounded up to six decimal places. The governing
sample occurs at 4.0 s. With a 2 mm radius the smallest modeled torsion
margin is **0.086772 N·m**. The ideal point-contact model still reports
an unsupported torsion. Actual contact area, pressure distribution and
friction under the intended preload need measurement. This screen omits
pad deformation, detachment, transient grip forces and body rotational inertia.

#### Limit mean contact pressure on each pad

For the previous 2 mm pads, impose an illustrative 20 MPa mean-pressure
ceiling. Use an allowable established for the actual part and pad material
when interpreting this screen.

```sh
jq '.static_holding_path.parallel_jaw_grasp.max_mean_pad_pressure_pa=20000000' \
  /tmp/daedalus-finite-pad.json > /tmp/daedalus-pad-pressure.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-pad-pressure.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad |
        {passes,required_pad_radius_m,pressure}'
```

The positive-normal jaw reaches **31.9561 MPa at 4.0 s**. The opposing jaw
reaches **15.8767 MPa at 3.0 s**. Each pressure is its compressive normal
reaction divided by the full circular contact area. At 300 N mean preload
the pressure criterion increases the minimum common effective radius from
0.992032 mm for torsion alone to **2.528086 mm** rounded upward. The
reported radius covers both jaws and all loaded samples. A tangential
overload or positive torsion demand with zero friction reserve leaves the
required radius undefined. Mean pressure assumes full contact and excludes
local edge pressure and material deformation.

#### Select a constant preload at a fixed pad radius

The pressure-limited report also gives the interval of constant mean
preloads that meets all sampled friction, torsion and pressure conditions.
For each sample, each jaw's shear demand bounds preload from below.
The two disks must also retain enough combined friction capacity for the
torsional moment. Each jaw's normal pressure bounds preload from above.
Intersecting these intervals retains the time and criteria governing
each end. An empty intersection reports the conflicting bounds.

With the 2 mm radius and 20 MPa cap above, friction at 3.5 s requires
at least **248.082 N** while pressure at 4.0 s permits at most
**149.756 N**. Changing the radius to **2.5 mm** increases the upper bound
to **291.127 N**. A **270 N** setpoint falls inside that interval.

```sh
jq '.static_holding_path.parallel_jaw_grasp +=
    {soft_finger_pad_radius_m:0.0025,preload_per_jaw_n:270}' \
    /tmp/daedalus-pad-pressure.json > /tmp/daedalus-pad-setpoint.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-pad-setpoint.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad |
        {passes,constant_preload_interval}'
```

#### Specify a bounded preload tracking error

If the controller can deviate from its mean per-jaw command by up to
`preload_tolerance_n` in either direction, the commanded value must sit at
least that far from each end of the achieved-preload interval. The
tracking report includes the midpoint, its maximum symmetric error and
the error capacity at the specified command.

```sh
jq '.static_holding_path.parallel_jaw_grasp.preload_tolerance_n=20' \
    /tmp/daedalus-pad-setpoint.json > /tmp/daedalus-pad-command.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-pad-command.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad.constant_preload_interval.command_tracking'
```

For 2.5 mm pads and a ±20 N error, **270 N** passes. The allowable command
interval runs from approximately **268.082 to 271.127 N**. Centering the
command at **269.604375 N** allows a symmetric error of approximately
**21.522834 N**. At 270 N the pressure bound limits the error to
**21.127209 N**. These margins apply to the scalar mean preload under
the sampled load cases. Independent errors at the two contacts require a
different contact-force model.

#### Select a controller preload increment

Set `parallel_jaw_grasp.preload_step_n` to a positive command increment.
The controller grid starts at zero. Grid indices within the reported
tracking-safe interval are admissible, including either endpoint. The
recommendation is closest to the interval midpoint. An exact tie selects
the lower index. Omitting the tracking tolerance uses a zero error bound.

```sh
jq '.static_holding_path.parallel_jaw_grasp.preload_step_n=2' \
    /tmp/daedalus-pad-command.json > /tmp/daedalus-pad-grid.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-pad-grid.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad.constant_preload_interval.command_tracking.command_grid'
```

At ±20 N tracking error, index **135** is the only admissible 2 N step.
The resulting **270 N** command leaves another **1.127209 N** to the nearest
edge of the tracking-safe interval. Grid arithmetic uses the shortest
round-trip decimal representations of the numerical step, specified command
and published inward-rounded bounds. The report preserves the recommended
setting as an integer index and an exact decimal string. A supplied command
such as `0.30000000000000004` is off a `0.1` grid.

#### Limit the actual reaction on either jaw

Set `parallel_jaw_grasp.max_jaw_force_n` to the maximum allowed compressive
normal reaction on **each** contact. A mean preload command of 270 N can
produce a substantially higher reaction on one side when the payload
requires force along the closing axis. The rating applies to each actual
reaction before the tracking tolerance and controller grid are evaluated.

```sh
jq '.static_holding_path.parallel_jaw_grasp.max_jaw_force_n=390' \
  /tmp/daedalus-pad-grid.json > /tmp/daedalus-pad-force.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-pad-force.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad |
      {jaw_force,interval:.constant_preload_interval}'
```

At the 270 N setpoint the positive-normal jaw reaches **371.571873 N**
at 4.0 s. A 390 N ceiling passes for this setpoint and limits the achieved
mean preload to **288.428127 N**. Allowing ±20 N tracking error leaves
commands between approximately 268.081541 and 268.428127 N. A 2 N grid
has no setting in this interval. With a 370 N ceiling even the specified
setpoint fails. Increasing pad radius cannot repair that force overload.
This check models the normal contact reactions. Linkage transmission and
actuator current limits require their own analysis.

#### Size a motor for one opposed-thread closing screw

Model one motor rotating a screw with right- and left-hand threads of
equal lead. Enter jaw travel per revolution of the screw, motor revolutions
per screw revolution, the overall forward closing efficiency and the motor's
available steady closing torque. One screw revolution advances both jaws,
so the gap closes by twice the entered lead.

```sh
jq '.static_holding_path.parallel_jaw_grasp.opposed_screw_drive={
      lead_per_jaw_m_per_rev:0.002,motor_to_screw_ratio:4,
      closing_efficiency:0.5,motor_torque_limit_nm:0.09}' \
  /tmp/daedalus-pad-grid.json > /tmp/daedalus-pad-screw.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-pad-screw.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad |
        {opposed_screw_drive,constant_preload_interval}'
```

At a mean preload of 270 N per jaw the two reactions sum to 540 N.
A 2 mm lead, 4:1 reduction and 50% aggregate closing efficiency require
**0.085944 N·m** at the motor. The 0.09 N·m motor ceiling permits a
maximum mean preload of **282.743339 N**. The 270 N setpoint passes at
nominal force. The available range of 248.081541–282.743339 N cannot
accommodate the specified ±20 N error. The inverse bound enters the
command and grid checks alongside the pressure and per-jaw force limits.

The shaft torque equals the sum of the normal reactions times the per-jaw
lead divided by `2π × reduction × closing efficiency`. This virtual-work
calculation models slow forward closure under the specified load. Starting
friction, acceleration, reverse efficiency, self-locking, holding current
and heating need separate data.

#### Time the unloaded approach to the workpiece

A symmetric opposed screw closes the jaw gap by twice the per-jaw travel.
The approach starts and ends at zero motor speed. Supply the available
motor speed and equal acceleration/deceleration limits for this unloaded
move, together with its time budget.

```sh
jq '.static_holding_path.parallel_jaw_grasp.opposed_screw_drive.free_approach={
      gap_reduction_m:0.024,time_budget_s:0.75,motor_max_speed_rad_s:200,
      motor_max_acceleration_rad_s2:800}' \
  /tmp/daedalus-pad-screw.json > /tmp/daedalus-screw-approach.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-screw-approach.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad.opposed_screw_drive |
        {loaded_torque_passes:.passes,free_approach}'
```

A 24 mm gap reduction with 2 mm lead per jaw requires **6 screw revolutions**
and **24 motor revolutions** at 4:1 reduction. The motor accelerates for
0.25 s, cruises for 0.503982 s at 200 rad/s, and decelerates for 0.25 s.
The minimum time of **1.003983 s** (rounded upward) exceeds the 0.75 s
budget by approximately 0.254 s. Shorter strokes can use a triangular
speed profile. The acceleration limit is a supplied free-motion capability.
The calculation excludes contact dynamics, preload buildup, jerk, and
controller latency. The caller allocates this time in the handling schedule.

#### Estimate the time from approach start to a settled preload

After the jaws stop at contact, the serial timing model raises the mean
per-jaw preload from zero at a supplied constant rate, then waits for a
specified settling time. The ready deadline is measured from the start
of free approach. The following rate and settling time are illustrative.

```sh
jq '.static_holding_path.parallel_jaw_grasp.opposed_screw_drive.free_approach.force_buildup={
      mean_preload_ramp_n_s:1000,settling_allowance_s:0.05,ready_deadline_s:1.35}' \
  /tmp/daedalus-screw-approach.json > /tmp/daedalus-screw-ready.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-screw-ready.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad.opposed_screw_drive.free_approach |
        {approach_budget_passes:.passes,force_buildup}'
```

At 1,000 N/s per jaw, reaching the commanded 270 N takes **0.270 s**.
Combining the unloaded approach, the ramp and 0.050 s settling gives a
minimum ready time of **1.323983 s** (rounded upward). The 1.35 s overall
deadline has **0.026018 s** margin. The separate 0.75 s approach budget
is still exceeded, and the screw torque rating still limits tracking
headroom. The ramp rate and settling allowance require measured
force-versus-time data for the actual controller, part and pads. This
estimate covers the timing sequence only.

#### Select a preload command that also meets the timing requirements

When the screw drive has a force-buildup deadline and the controller uses
a preload grid, `command_grid.ready_selection` intersects the tracking-safe
commands with both timing requirements. The earliest ready time includes
the minimum free approach, a ramp to the chosen command, and settling.
Among commands satisfying both deadlines, the report selects the one
nearest the original mechanical interval midpoint, choosing the smaller
index at a tie.

```sh
jq '.static_holding_path.parallel_jaw_grasp |= (
    .preload_tolerance_n=5 |
    .opposed_screw_drive.free_approach.time_budget_s=1.1 |
    .opposed_screw_drive.free_approach.force_buildup.ready_deadline_s=1.315)' \
  /tmp/daedalus-screw-ready.json > /tmp/daedalus-ready-grid.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-ready-grid.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad.constant_preload_interval.command_tracking.command_grid'
```

With ±5 N tracking error and 2 N increments, indices 127–138 meet the
mechanical constraints. The 1.315 s ready deadline admits indices
**127–130**. The mechanical preference was 266 N. The timing-qualified
choice is **260 N** (index 130), ready after **1.313983 s** rounded upward.
The originally specified 270 N misses this deadline. Reinstating the
0.75 s approach budget leaves the joint selection empty at every preload.
The ramp model uses a command setpoint and the specified ramp rate.

#### Account for controller delay and a slower preload ramp

A loaded controller can start its force ramp late and build force more
slowly than the nominal rate. Supply an upper bound on the added serial
delay and a fractional shortfall from the nominal ramp rate. The timing
screen applies both at once. With either input, the command recommendation
uses the worst case and retains the nominal selection for comparison.

```sh
jq '.static_holding_path.parallel_jaw_grasp.opposed_screw_drive.free_approach.force_buildup +=
    {controller_delay_s:0.002,ramp_rate_shortfall_fraction:0.01}' \
  /tmp/daedalus-ready-grid.json > /tmp/daedalus-ready-robust.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-ready-robust.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad.constant_preload_interval.command_tracking.command_grid.ready_selection'
```

With 2 ms additional delay and a 1% shortfall, the worst-case rate is
990 N/s. For the 1.315 s deadline the remaining grid commands are **254
and 256 N**. At the recommended 256 N the nominal ready time is 1.309982 s
and the worst-case time is **1.314568 s**. The nominal-only recommendation
was 260 N. These are assumed bounds on the force-control phase. The free
approach has its own speed, acceleration and deadline check.

The same report's `ready_selection.additional_controller_delay` gives the
largest extra serial controller delay that fits the ready deadline, above
the 2 ms already budgeted. At the recommended 256 N command this allowance
is **0.431904 ms** rounded downward. Selecting the lowest feasible command,
254 N, increases it to **2.452106 ms**. Both assume the bounded 990 N/s
ramp. Each increment is rounded inward against the original deadline check.
An empty grid or a missed approach budget leaves both witnesses empty.

#### Size the ramp-rate requirement for a controller upgrade

Read `ready_selection.minimum_nominal_ramp_rate` from the bounded-delay
example above. It solves for the smallest nominal force ramp rate that
meets the deadline after the specified shortfall and delay. The two target
commands come from the mechanical grid before the current timing gate, so
the rate can be sized even when the installed controller is too slow.

At 2 ms delay and 1% shortfall, the mechanically preferred **266 N**
requires at least **1,037.330 N/s** rounded upward. The weakest mechanically
feasible command, **254 N**, requires **990.534 N/s** rounded upward.
The 1,000 N/s controller therefore meets the requirement for 254 N.
The calculation uses the remaining time after approach, settling and delay.
A failed approach budget blocks selection independently of ramp rate.

#### Bound unloaded acceleration with a motor-side torque budget

Add a motor-side equivalent inertia, an upper bound on drag torque, and a
lower bound on available dynamic torque across the approach speed range.
The symmetric profile reserves the drag allowance during acceleration and
braking. The effective acceleration is the lesser of the requested value
and the available torque after drag divided by equivalent inertia. Include
rotor, reflected transmission and moving jaw inertia once in this input.

```sh
jq '.static_holding_path.parallel_jaw_grasp.opposed_screw_drive.free_approach.motor_dynamics={
      equivalent_inertia_kg_m2:0.0001,drag_torque_nm:0.02,available_dynamic_torque_nm:0.09}' \
  /tmp/daedalus-ready-robust.json > /tmp/daedalus-approach-inertia.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-approach-inertia.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad |
        {approach:.opposed_screw_drive.free_approach,selection:.constant_preload_interval.command_tracking.command_grid.ready_selection}'
```

The illustrative values reduce acceleration from 800 to approximately
**700 rad/s²**. The 24 mm approach now takes **1.039697 s**. It fits the
1.1 s free-motion allowance, but no robust preload command reaches the
1.315 s ready deadline at the specified ramp rate. The closing torque
calculation describes the subsequent loaded phase.

#### Determine the motor torque needed for pickup

The same `ready_selection.minimum_dynamic_motor_torque` report solves for
the minimum motor-side torque at the mechanically preferred and lowest
admissible grid commands. It deducts buildup, delay and settling from the
ready deadline and applies the separate free-approach budget. The shorter
time sets the acceleration requirement. The inversion uses the appropriate
triangular or speed-limited trapezoidal motion profile and preserves the
specified motor speed and acceleration limits.

At **254 N**, the example requires **0.097816 N·m** nominally and
**0.099223 N·m** with the bounded ramp shortfall and delay (rounded
upward). The latter corresponds to **792.229476 rad/s²**, governed by
the ready deadline. At the preferred **266 N** even the requested
800 rad/s² acceleration limit is insufficient. A torque increase alone
cannot qualify that command. These are free-motion dynamic ratings. The
loaded screw closing torque is assessed separately.

Each target command also reports `inertia_capacity` at the installed
dynamic motor torque. The calculation divides the available torque after
drag by the acceleration needed to meet both deadlines. The upper bound is
rounded downward for replay, and headroom is the bound minus the specified
motor-side equivalent inertia. For the 254 N command, 0.09 N·m available
with 0.02 N·m drag permits **8.99562 × 10⁻⁵ kg·m²** nominally or
**8.83582 × 10⁻⁵ kg·m²** under the bounded shortfall and delay (values
rounded downward). Relative to the specified 10⁻⁴ kg·m², the bounded case
requires an inertia reduction of approximately **11.64%**. For the 266 N
command, reducing inertia alone cannot overcome the 800 rad/s² cap.

#### Derive motor-side inertia from drive components

As an alternative to a measured equivalent inertia, specify motor rotor
inertia, screw inertia about its axis and translating mass per jaw. With
reduction N (motor revolutions per screw revolution), lead L per jaw,
and equal jaw masses m, the kinetic-energy equivalent is
`Jrotor + Jscrew/N² + 2m(L/(2πN))²`. This uses ideal velocity ratios.
Closing efficiency applies to loaded forward work, while free-motion
losses enter the separate motor-side drag allowance. Include other moving
components in the measured equivalent if their inertia is material.

```sh
jq '.static_holding_path.parallel_jaw_grasp.opposed_screw_drive.free_approach.motor_dynamics |=
    (del(.equivalent_inertia_kg_m2) | .inertia_components={motor_rotor_inertia_kg_m2:0.00007,
      screw_inertia_kg_m2:0.00024,moving_mass_per_jaw_kg:0.2})' \
    /tmp/daedalus-approach-inertia.json > /tmp/daedalus-drive-components.json
d=docs/physical_ai
.venv/bin/python -m projects.manipulator.drive_mount_gravity \
  "$d/offset-grip-flex-bom.csv" "$d/offset-grip-flex-masses.json" \
  "$d/offset-grip-mount-poses.json" --static-loads /tmp/daedalus-drive-components.json \
  | jq '.static_holding.static_holding_path.parallel_jaw_grasp.soft_finger_pad.opposed_screw_drive.free_approach.motor_dynamics'
```

The illustrative parts contribute 0.000070, 0.000015 and
0.000000002533 kg·m² respectively. Their combined motor-side inertia is
**8.5002533 × 10⁻⁵ kg·m²**. The arm's 24 mm gripper approach then takes
**1.003983 s** rounded upward. The timing and sizing checks use this same
equivalent inertia.

#### Estimate screw inertia from a uniform shaft

For the preceding component study, replace `screw_inertia_kg_m2` with
`"screw_shaft":{"outer_diameter_m":0.02,"inner_diameter_m":0.01,"length_m":0.3,"density_kg_m3":7850}`
inside `inertia_components`, then rerun the same command. A zero inner
diameter represents solid stock. For a 20 mm OD shaft with a 10 mm bore,
the 300 mm uniform section weighs **0.554884 kg** and has an axial inertia
of **3.468024 × 10⁻⁵ kg·m²**. With the preceding rotor, jaws and 4:1
reduction, the effective motor-side inertia is **7.217005 × 10⁻⁵ kg·m²**.
The reported mass and inertia describe the cylindrical stock. Thread
grooves, end machining, couplings and other rotating parts require
measured or CAD-derived inertia for an as-built estimate.

#### Check static shaft twist and outer-fiber shear

In the preceding `screw_shaft` object, add
`"static_torsion":{"torque_nm":-10,"shear_modulus_pa":80000000000,"max_shear_stress_pa":10000000,"max_twist_rad":0.001}`
and rerun the same command. The uniform shaft has polar area moment
`π(Do⁴ − Di⁴)/32`. Under the specified constant internal torque T the
outer-fiber shear magnitude is `|T| Do/(2J)` and the signed end-to-end
twist is `T L/(G J)`. The result appears in
`motor_dynamics.screw_shaft.static_torsion`.

For the 20 mm OD, 10 mm bore and 300 mm span, −10 N·m gives
**6.791 MPa** peak shear and **−2.546 mrad** twist. The illustrative
10 MPa shear limit passes and the 1 mrad twist limit fails. The user
supplies the shaft torque independently of the motor timing calculation.
This linear elastic circular-section model excludes thread roots,
stress concentrations, combined loading and fatigue.

#### Check transverse bending at the shaft midpoint

In the same `screw_shaft` object, add
`"static_bending":{"center_load_n":-100,"young_modulus_pa":200000000000,"max_stress_pa":13000000,"max_deflection_m":0.00015}`.
The model uses the shaft length as the distance between ideal simple end
supports. A signed central point load F gives midpoint moment FL/4 and
deflection FL³/(48EI), with I half the polar area moment. When constant
torsion is supplied, the stress check evaluates von Mises stress at the
midspan outer fiber using the local bending normal stress and torsional
shear. Without torsion it checks the absolute bending stress.

The example deflects **−38.197 µm** against a 150 µm limit. Bending
alone gives **10.186 MPa**. With the previous −10 N·m torque the equivalent
stress rises to **15.559 MPa**, exceeding the 13 MPa ceiling. The
small-deflection beam screen excludes thread-root stress concentration,
bearing compliance, transverse shear stress and deformation, and local
contact stress at the load and supports.

#### Screen both ends of the specified shaft bore range

Add `"inner_diameter_limits_m":[0.008,0.012]` to the 10 mm nominal
`screw_shaft` in the preceding bending and torsion example. Rerun the
same command and inspect `motor_dynamics.screw_shaft.bore_tolerance`.
Each specified bore receives a separate geometric and structural replay
at fixed outside diameter, span, material and load.

| Bore | Mass | Motor-side inertia | Von Mises stress | Twist magnitude | Midspan deflection magnitude |
| --- | --- | --- | --- | --- | --- |
| 8 mm | 0.62147 kg | 7.22554 × 10⁻⁵ kg·m² | 14.970 MPa | 2.450 mrad | 36.751 µm |
| 12 mm | 0.47350 kg | 7.20149 × 10⁻⁵ kg·m² | 16.759 MPa | 2.743 mrad | 41.142 µm |

At 254 N the bounded timing study permits 8.83582 × 10⁻⁵ kg·m²,
so both end cases satisfy the inertia requirement. Each fails the
specified 13 MPa combined-stress and 1 mrad twist ceilings. The
`bore_endpoint_inertia_capacity` records under each inverse torque target
show the corresponding timing-only margin. The primary approach profile
uses the nominal bore. The endpoint study covers the stated smooth-shaft
cases and does not model variation in the outer diameter or thread roots.

#### Screen independent outside-diameter and bore limits

Add `"outer_diameter_limits_m":[0.019,0.021]` beside the preceding bore
limits and rerun the shaft study. `diameter_tolerance.corners` reports
four combinations, and `governing_corners` identifies all ties for the
highest inertia and configured structural demand magnitudes. With only
an outside-diameter range the study retains the nominal bore.

At **21 mm OD and 8 mm bore** the motor-side inertia reaches its largest
value of **7.27536 × 10⁻⁵ kg·m²**. All four values fit the 254 N command's
bounded inertia ceiling of 8.83582 × 10⁻⁵ kg·m². At **19 mm OD and 12 mm
bore**, the opposite corner, combined stress reaches **20.233 MPa**,
midspan deflection magnitude **52.284 µm** and twist magnitude **3.486
mrad**. The 13 MPa and 1 mrad limits are exceeded. The per-command
`diameter_corner_inertia_capacity` entries cover timing at each specified
cross section. Structural acceptance is reported separately.

#### Include radial support compliance

Add `"supports":{"left_stiffness_n_m":1000000,"right_stiffness_n_m":500000,"left_max_reaction_n":60,"right_max_reaction_n":45}`
inside `static_bending` and repeat the preceding shaft study. For the
central −100 N load each support exerts +50 N on the shaft by equilibrium.
The support displacements are −50 µm and −100 µm. The midpoint of the
support line settles by −75 µm, which adds to the beam's elastic deflection.
The nominal assembly moves **−113.197 µm** at midspan. The 19/12 mm
corner reaches **−127.284 µm**.

The left support meets its 60 N rating. The right exceeds its 45 N rating
by 5 N, independently of shaft diameter. Omit a side's rating to report
its reaction without a rating verdict. Supports are ideal bilateral linear
springs with freely rotating ends. Under unequal settlement the midpoint
need not be the point of maximum absolute displacement along the shaft.

#### Locate peak displacement between compliant supports

The displacement limit now covers the full span. Read
`static_bending.peak_span_displacement` for the position measured from the
left support and a conservative magnitude bound. The midpoint value and its
separate pass flag remain available. The model adds the straight line
between the support settlements to the simply supported beam's cubic
deflection on each half-span. It checks the extrema of this shape,
including a support endpoint when it governs.

For the preceding nominal shaft, the midpoint moves **113.197 µm** in
magnitude, but the maximum is **116.165 µm** at **187.383 mm** from the
left support. A 115 µm limit would pass at midspan and fail over the full
span. At the 19/12 mm corner the maximum is **129.398 µm** at **176.195 mm**
from the left support. Both full-span comparisons pass the original 150 µm
limit. The independent reaction-rating check still fails on the right.

#### Size radial supports against the full-span displacement limit

Set `static_bending.size_support_stiffness` to `true` and
`max_deflection_m` to `0.000115` in the preceding study.
`support_stiffness_sizing.equal` sizes both supports to the same stiffness.
With explicit supports the two additional cases hold one side at its
specified stiffness and size the opposite side. Each candidate is checked
against the continuous span maximum. An unattainable target carries a
status and the displacement witness with the adjustable support made rigid.

| Required support stiffness | Nominal 20/10 mm shaft | 19/12 mm corner |
| --- | ---: | ---: |
| Equal left and right, each | 0.651018 MN/m | 0.797249 MN/m |
| Left, with right fixed at 0.5 MN/m | 1.067031 MN/m | 4.394993 MN/m |
| Right, with left fixed at 1 MN/m | 0.509543 MN/m | 0.671574 MN/m |

Values in the table round upward. Each bound addresses displacement only.
Changing radial stiffness leaves the statically determinate support
reactions and the independent shaft stress check unchanged.

#### Allow for support stiffness below nominal

Set `static_bending.max_deflection_m` to `0.000135`. In the preceding
`supports` object set `left_stiffness_shortfall_fraction` to `0.125`
and `right_stiffness_shortfall_fraction` to `0.25`. Rerun the shaft study
and inspect `static_bending.support_stiffness_tolerance` at nominal geometry
and at each specified diameter corner. An omitted side's shortfall is zero.

For a single transverse center load, reducing either support stiffness adds
settlement in the load direction throughout the span. The full-span maximum
therefore occurs at the two minimum stiffnesses, here 0.875 MN/m on the
left and 0.375 MN/m on the right. For the nominal shaft the resulting peak
is **140.743 µm**, exceeding the 135 µm limit despite a nominal-stiffness
peak of 116.165 µm. At the 19/12 mm diameter corner the peak reaches
**152.615 µm** at 192.433 mm from the left support. These fractional bounds
are specified design inputs. They do not change the statically determinate
reactions or the shaft stress calculation.

#### Specify nominal support ratings with unequal stiffness shortfalls

Enable `static_bending.size_support_stiffness` in the preceding 135 µm
tolerance study. Read `nominal_support_stiffness_sizing` for nominal ratings.
For equal nominal supports, the left and right achieved stiffnesses can
differ because their shortfalls are 12.5% and 25%. When one nominal
rating stays fixed, its own shortfall applies during the inverse check.

At nominal shaft geometry the minimum equal nominal rating is **0.641124
MN/m** on each side. At the 19/12 mm corner it rises to **0.749587 MN/m**.
Alternatively, keeping the left nominal rating at 1 MN/m requires at least
**0.637907 MN/m** nominal on the right at that corner. Keeping the right
nominal rating at 0.5 MN/m makes the 135 µm target unattainable there
even with an ideally rigid left support. Values are rounded upward.
These requirements cover displacement; use the separate reaction and
stress verdicts when qualifying the assembly.

#### Reserve part of the displacement budget

Set `static_bending.deflection_reserve_m` to `0.000015` in the preceding
135 µm study and rerun the same command. The report shows the specified
limit, the 15 µm design allowance and the resulting **120 µm** available
for modeled displacement. The allowance is subtracted once before the
midpoint, full-span and support-tolerance checks and both inverse sizing
calculations. A reserve equal to the specified limit allows zero modeled
displacement only.

At the 19/12 mm corner with both specified stiffness shortfalls, modeled
peak displacement is still 152.615 µm. The effective budget is exceeded
by **32.615 µm**. Equal nominal support ratings of at least **0.915366
MN/m each** meet the displacement criterion. Stress and reaction checks
retain their own limits.

#### Redesign the transfer shaft for a 60 nm displacement reserve

Run `.venv/bin/python -m scripts.check_transfer_holding --redesign` at the
repository root. The study starts at 18.000 mm nominal OD and tests 1 µm
nominal increments through 18.050 mm, retaining the ±20 µm OD tolerance
and 11.7 mm nominal bore with ±0.1 mm bore tolerance. Nominal support
stiffnesses are 1,000/840 MN/m with a 5% right-side shortfall. A 60 nm
reserve leaves 19.94 µm from the 20 µm displacement allowance.

**18.012 mm** is the first nominal OD on this grid that passes the four
structural corner checks. The minimum OD and maximum bore govern
displacement. At 18.011 mm the modeled displacement exceeds the available
budget by 0.189 nm; at 18.012 mm it clears the budget by 5.235 nm.
Nominal shaft mass increases **0.533 g**, to 231.254 g. These tiny margins
are numerical differences within the specified model. The archived
`docs/physical_ai/offset-grip-transfer-redesign.json` records the tested
sizes and their maximum shaft inertia. Drive timing with the redesigned
shaft requires a separate replay.

Run `python -m scripts.check_transfer_holding --redesign-timing` to replay the 285 N per-jaw command at all four diameter corners. The 18.012 mm stock meets the modeled 1.05 s approach and 1.354 s pickup deadlines. Maximum inertia occurs at 18.032 mm OD and 11.600 mm bore. The torque-limited acceleration is 768.839 rad/s² against the requested upper limit of 800 rad/s². Free approach takes 1.014115 s. With a 990 N/s ramp, 2 ms controller delay and 50 ms settling allowance, pickup takes 1.353994 s. The remaining time falls from 13.490 µs on the original stock to 6.363 µs on the redesign. Actual controller latency and ramp variation require measurement at this scale.

Run `python -m scripts.check_transfer_holding --delay-budget` to size the controller delay and force ramp at 285 N per jaw. For the 18.012 mm shaft and 1.354 s deadline, a nominal 1,000 N/s ramp with a 1% shortfall permits a total controller delay of 2.00636295 ms at the governing 18.032 mm OD and 11.600 mm bore. That leaves 6.363 µs above the specified 2 ms delay. At total delays of 2.010, 2.100 and 3.000 ms, the respective minimum nominal ramp requirements are 1,000.012635, 1,000.325372 and 1,003.463537 N/s (rounded upward). Each threshold was replayed at all four diameter corners. These calculations specify controller performance for the serial approach, force buildup and settling model. Hardware latency and force response require measurement.

Run `python -m scripts.check_transfer_holding --rate-grid --rate-cap-n-s 1004` to select a controller setting in whole N/s increments. With a 3 ms delay, 1% ramp shortfall and 285 N command, a 100 µs reserve on the 1.354 s deadline requires pickup by 1.353900 s. The minimum setting is **1,004 N/s**. Its worst pickup takes 1.353847 s at 18.032 mm OD and 11.600 mm bore, leaving 153.290 µs to the deadline and 53.290 µs beyond the reserve. At 1,003 N/s the same shaft takes 1.354133 s. Both settings were evaluated at all four diameter corners. A cap below 1,004 N/s yields no selection. The cap represents the controller capability supplied by the designer.

Run `python -m scripts.check_transfer_holding --ticks` to compare controller sampling periods for the 285 N command. Approach begins on tick zero. A periodic controller first observes readiness on the tick at or after physical completion. The model retains the 3 ms controller delay and applies sampling only to the final readiness indication. The reserved observation deadline is 1.353900 s. Across all four diameter corners, 100, 500 and 1,000 µs periods require minimum nominal ramps of **1,004, 1,006 and 1,007 N/s**, respectively. Their latest observed readiness times are 1.353900, 1.353500 and 1.353000 s. At one N/s below each selection, those times become 1.354200, 1.354000 and 1.354000 s. An asynchronous start, clock jitter or intermediate stages gated on ticks would require a different timing model.

Run `python -m scripts.check_transfer_holding --phase` when approach can start anywhere in the controller cycle. With regularly spaced ticks and immediate recognition on a tick, final readiness can wait from zero to just under one period. The sum of physical completion time and one period is therefore the supremum across all phases. To retain the 100 µs reserve, that sum must be at most 1.353900 s at every shaft corner. For 100, 500 and 1,000 µs periods, the minimum whole-N/s settings rise from the synchronized values of 1,004, 1,006 and 1,007 to **1,005, 1,006 and 1,008 N/s**. For example, at 1,000 µs and 1,007 N/s, a first tick 946.247 µs after approach starts leads to observation at 1.353946 s on the 18.032 mm OD and 11.600 mm bore corner. This misses the reserved deadline by 46.247 µs. The study assumes a fixed tick period and models sampling only at the final readiness indication.

Run `python -m scripts.check_transfer_holding --jitter` for a 1 ms nominal controller period with arbitrary phase. Each scheduled timestamp can shift independently by ±50 µs. With no skipped update, one early sample followed by one late sample gives a maximum gap of 1.100 ms. A single skipped update increases this to 2.100 ms. The whole-N/s setting remains 1,008 for 1.100 ms and rises to 1,012 for 2.100 ms. Across all four shaft corners, those settings permit gaps of up to 1.191115 and 2.319945 ms, respectively, while preserving 100 µs before pickup deadline. At 1,011 N/s the permitted gap is only 2.038575 ms. The report includes a local pair of update timestamps that misses the reserved deadline for each failing corner. This model applies jitter to the final readiness observation and assumes no more than one successive missed update.

Run `python -m scripts.check_transfer_holding --period-budget --rate-cap-n-s 1008` to select the longest whole-microsecond update period for the 285 N transfer. The model rounds the ramp cap down to a whole N/s setting. At 1,008 N/s the limiting shaft corner permits a gap of 1,191.115 µs. With ±50 µs timestamp jitter this leaves a nominal period of **1,091 µs** if every update arrives, or **545 µs** if one update may be skipped. The corresponding next settings, 1,092 and 546 µs, both allow a 1,192 µs gap and fail the 100 µs pickup reserve. With zero jitter and no skipped updates the maximum is 1,191 µs. A cap of 1,004 N/s permits 53 µs in that ideal case and no positive period under ±50 µs jitter. All verdicts refer to final readiness sampling at arbitrary phase across the four manufactured shaft corners.

Run `python -m scripts.check_transfer_holding --command-window` to intersect pickup timing with the archived force-command grid. Under the 0.110 N·m closing torque limit, the sampled transfer requires at least 271.860 N per jaw for coupled torsion and allows at most 318.829 N at the governing jaw-force site. With ±10 N tracking error, only **285 and 300 N** remain on the 15 N grid. At 1,008 N/s, ±50 µs timestamp jitter and one missed update, a 545 µs nominal period admits 285 N with 1.115 µs beyond the required 100 µs reserve. Increasing the period to 546 µs leaves no admissible command. At 1 ms, 1,012 N/s admits 285 N only. At 1,070 N/s both commands qualify, with 1.479 ms beyond the reserve for 300 N. These cases share a 3 ms controller delay, a 1% ramp shortfall and the same four shaft corners. The higher ramp settings are design inputs requiring hardware characterization.

Run `python -m scripts.check_transfer_holding --command-structure` to replay the 18.012 mm shaft at both tracking endpoints of each gripper command. The opposed-screw model uses 2 mm lead per jaw, 4:1 reduction and 50% aggregate closing efficiency. Multiplying the model motor torque by four gives a conservative input-section shaft torque assuming the gearbox transmits torque ideally and all closing losses occur downstream. The earlier 0.400 N·m reference is a separate load case. The transverse midspan force stays at the specified 100 N.

At the high tracking endpoints of 295 and 310 N per jaw, the respective shaft torques are 0.375606 and 0.394704 N·m. At minimum OD and maximum bore the combined stresses are 10.7523 and 10.7546 MPa against 15 MPa allowable, and twists are 111.997 and 117.692 µrad against 140 µrad allowable. Both retain 5.235 nm of peak-span margin beyond the 60 nm reserve at the specified support shortfall. With 1 ms updates, ±50 µs jitter and one skipped update, 1,012 N/s admits 285 N, while 1,070 N/s admits both commands. These are smooth-shaft static load cases. Thread roots, distributed drive torque and transient stress require separate characterization.

Run `python -m scripts.check_transfer_holding --transverse` to size the static midspan force independently of the jaw preload. The 18.012 mm shaft admits **100.026259 N** for either the 285 or 300 N grip command on a 1 µN calculation grid. At **100.026260 N**, full-span deflection exceeds the 19.940 µm working limit on the 17.992 mm OD, 11.800 mm bore corner with the right support at 798 MN/m. This occurs at both tracking endpoints for each command. The larger closing torque at 300 N increases combined stress while the unchanged transverse compliance controls the force ceiling. The model allows only 0.026259 N above the specified 100 N transverse load. The grid resolves the numerical switch between verdicts. Material, fixture and load measurements determine achievable physical accuracy.

Run `python -m scripts.check_transfer_holding --overload` to resize the transfer shaft for a 105 N midspan load. Within the 18.012 to 19.000 mm nominal OD range at 1 µm increments, **18.193 mm** is the smallest stock that qualifies both commands at both ±10 N tracking endpoints and all four diameter corners. The preceding 18.192 mm stock misses the reserved displacement limit by 0.529 nm. The selected stock clears it by 4.793 nm. Increasing nominal OD raises mass from 231.254 to 239.334 g, an 8.080 g increase for the 200 mm shaft.

The additional inertia costs 109.245 µs of pickup timing margin at the governing diameter corner. At 1,008 N/s, 545 µs updates no longer admit 285 N. At 1,070 N/s, 1 ms updates, ±50 µs timestamp jitter and one missed update, both 285 and 300 N still qualify. Margins beyond the required 100 µs reserve are 15.530 ms and 1.370 ms, respectively. The study treats the 5% increase as a specified static transverse load and retains the previous material, support and controller assumptions.

Run `python -m scripts.check_transfer_holding --lightweight` to compare mass and worst-case shaft inertia at 105 N transverse load. The study considers nine nominal bores from 11.7 to 15.7 mm at 0.5 mm increments and nominal ODs from 18.012 to 20.500 mm at 1 µm increments. Each bore retains its smallest structurally passing OD. Larger ODs at the same bore increase both nominal mass and worst inertia. The ±20 µm OD and ±100 µm bore tolerances apply throughout. Both 285 and 300 N commands qualify at all nine selected sections under the archived 1,070 N/s timing case.

The lightest option is **19.765 mm OD × 15.700 mm bore, 177.767 g**, saving 61.567 g relative to the 18.193 × 11.700 mm option. Moving material outward increases worst shaft inertia from 1.416917 × 10⁻⁵ to 1.448957 × 10⁻⁵ kg·m². The worst reserved timing margin decreases from 1.370016 to 1.317319 ms. All nine sections are nondominated on the stated grid. For each bore, the outer envelope and interfaces must accommodate the selected OD.

Run `python -m scripts.check_transfer_holding --envelope-fit --housing-id-um 19600 --insert-od-um 13800 --housing-radial-clearance-um 100 --passage-radial-clearance-um 100` to screen the 105 N candidate grid for concentric installation. Supply the smallest housing ID and largest insert OD in whole µm. Each candidate uses its largest manufactured shaft OD and smallest bore. In this example the 14.2 and 14.7 mm nominal bores fit. The lighter **19.282 mm OD × 14.700 mm bore** weighs 191.997 g. It leaves 49 µm additional radial housing clearance and 300 µm additional radial insert clearance beyond the required 100 µm on each interface. At 19,502 µm housing ID and 14,400 µm insert OD both margins reach zero. Reducing the housing to 19,501 µm with the same insert eliminates every candidate. This concentric envelope calculation excludes eccentricity, runout, thermal expansion and bearing fit class.

Run `python -m scripts.check_transfer_holding --offset-fit --housing-offset-um 40 --passage-offset-um 20` for independently bounded radial offsets between the unloaded shaft centerline and each stationary mating centerline. The housing and insert diameters and required radial clearances accept the same options as `--envelope-fit`. At each of the four specified diameter corners, deduct the full-span 105 N displacement bound at minimum support stiffness from the available radial gap. This allows displacement to align with either offset. The insert and housing are assumed fixed relative to the support datum over the assessed span.

For the 19.600 mm housing and 13.800 mm insert, the concentric selection of 19.282 × 14.700 mm allows only 29.315 µm housing offset after shaft displacement and 100 µm required radial clearance. The specified 40 µm exceeds that allowance. Among the previous nine qualified stock options, **19.062 × 14.200 mm, 199.413 g** is now lightest. Housing margin is 99.303 µm and the limiting internal passage margin is 10.555 µm. Reducing the housing offset to 29 µm at unchanged insert offset recovers the lighter option. These are transverse centerline clearance estimates for the specified geometry corners. Angular misalignment, eccentric bore machining, spinning runout, relative motion of the mating hardware and bearing fit class require separate inputs.

Run `python -m scripts.check_transfer_holding --angle-fit --housing-angle-mrad 0.100 --passage-angle-mrad 0.050` to apply independent tilt bounds to the stationary housing and insert. Center offsets are specified in the **left support plane** of the unloaded shaft. Over the 200 mm span each relative mating axis can drift laterally by at most L tan θ. In planes normal to the shaft datum, a tilted cylindrical insert has maximum radial extent r sec θ. The passage check deducts its additional projected radius as well as center drift. The housing check uses the inscribed circle of its elliptical opening. Each interface also deducts its mounting offset and the same-stock worst full-span bending displacement. Summing the extrema allows adverse directions and can overestimate demand when the peak displacement occurs away from the far end. The calculation assumes straight cylindrical mating surfaces covering the assessed span, with axial end effects excluded.

With 40 and 20 µm mounting offsets, respectively, **19.062 × 14.200 mm** remains the lightest candidate. The example tilts leave 79.303 µm radial housing margin and **0.555 µm** radial passage margin. The separate maximum supported tilts are 0.496514 mrad at the housing and 0.0527764 mrad at the insert (rounded for display). At 0.053 mrad insert tilt this separate-extrema screen rejects all stock. The following span calculation revisits that boundary. These limits apply to the specified static geometry and load.

Run `python -m scripts.check_transfer_holding --span-fit --housing-angle-mrad 0.100 --passage-angle-mrad 0.053` to maximize bending displacement and mating-axis drift at the **same axial position**. The drift is linear in distance from the left support. Adding its far-end value to the adverse right support settlement lets the continuous beam solver locate the combined maximum on the two half-span cubics. Each diameter corner retains its own stiffness and available radial gap. The insert still incurs the tilted-cylinder projection loss.

At 0.053 mrad insert tilt, adding separate worst values gave a −0.044712 µm passage margin for the 19.062 × 14.200 mm stock. The combined peak occurs 109.584 mm from the left support, where displacement plus drift reaches 24.994730 µm. The remaining passage margin is **+5.005260 µm**. The housing margin is +88.397379 µm, governed at 118.741 mm. This recovers the 199.413 g candidate under the same load and installation assumptions. The check continues to allow adverse alignment of center offset, deflection and tilt.

The same `--span-fit` invocation also sizes each mating-axis tilt independently. For the 19.062 × 14.200 mm stock at the specified offsets, the largest housing angle supported by all four tolerance corners is **0.594671 mrad** (rounded), compared with 0.496514 mrad from separate extrema. At this boundary the housing reaches its limiting gap at the right support, 200 mm from the datum. The insert's limit rises from 0.0527764 to **0.0969437 mrad**, governed 118.368 mm from the datum at minimum OD and bore. The JSON records the last passing binary64 angle and the next failing angle, including their replayed margins. A null limit identifies an interface already outside its clearance budget at zero tilt. Use the unrounded values for model replay. Physical alignment precision depends on assembly measurements.

Run `python -m scripts.check_transfer_holding --runout --od-runout-um 10 --bore-runout-um 4` to include separate radial eccentricities of the OD and bore about the rotating datum. Inputs are **center-orbit amplitudes** in µm. For a round surface with pure parallel eccentricity, total indicator reading over one revolution is twice the amplitude. The example corresponds to 20 µm OD TIR and 8 µm bore TIR under that assumption. Deduct each amplitude once from its own interface budget, allowing any rotation phase. The calculation retains the concentric annulus for static stiffness and inertia and treats the declared eccentricities as clearance allowances. Ovality, axial wobble and unbalance-driven vibration need separate characterization.

At the 0.100/0.053 mrad housing/insert tilts, the selected 19.062 × 14.200 mm stock retains **78.397 µm** and **1.005 µm** radial margins, respectively. The fitted angle limits fall to 0.544671 mrad at the housing and 0.0621011 mrad at the insert. A 5.01 µm bore amplitude exhausts the passage margin at the specified tilt. Both flags also work with `--span-fit`, where omitted runout amplitudes default to zero.

At fixed tilt, `--runout` also returns the maximum radial eccentricity amplitude per interface with the specified mounting offsets held fixed. For the selected 19.062 × 14.200 mm stock these are **88.397379 µm OD and 5.005260 µm bore** (rounded). A second result scales both mounting offsets and both eccentricities together, preserving their proportions. The maximum common multiplier is **1.041885846**, or 4.189% above the specified inputs. The governing case is the minimum OD and minimum bore at the internal passage. The multiplier applies only to mounting offsets and runout. Tilt, bending, required radial clearances and part dimensions stay fixed. The JSON records the last passing setting and the next larger binary64 setting, together with their signed margins. Zero scalable demand can be unbounded. Insufficient clearance at zero receives a separate verdict.

Run `python -m scripts.check_transfer_holding --robust-fit` to compare lighter stock between the earlier 14.2 and 14.7 mm bores. The study evaluates 11 bores in 0.050 mm increments. At each bore it sizes the minimum structural OD in 0.001 mm increments for 105 N, then checks both gripper commands, pickup timing and same-position housing/insert clearance over four diameter corners. The installation demand scales the 40/20 µm mounting offsets and 10/4 µm eccentricity amplitudes together. Housing/insert tilt stays at 0.100/0.053 mrad.

At the original installation demand, **19.214 mm OD × 14.550 mm bore** is the lightest of these sections at **194.179 g**, saving 5.234 g from the earlier 14.2 mm option. Its housing limits the scale to 1.048065. At both 1.10× and 1.25× demand, **19.192 × 14.500 mm** is the lightest at **194.928 g**. The extra 0.749 g raises the supported scale to 1.268067, governed by maximum OD and maximum bore. Both selections admit 285 and 300 N with more than 1.33 ms beyond the pickup reserve. The comparison is bounded to this nominal bore grid and the minimum structurally passing OD at each bore.

The [transfer shaft drawing](../../docs/physical_ai/transfer-shaft.svg) shows the 105 N stock selected at 1.25× installation tolerance. Run `python -m scripts.draw_transfer_shaft` from the repository root to regenerate the English SVG from the structural and installation studies. The longitudinal view and enlarged annular section describe the smooth 200 mm blank used for mass and clearance calculations. Threads, journal interfaces, end details and finish require further definition before manufacture.

The [nominal STEP solid](../../docs/physical_ai/transfer-shaft.step) uses the same live 1.25× selection as the SVG. With the optional build123d CAD environment, run `python -m scripts.draw_transfer_shaft --step docs/physical_ai/transfer-shaft.step`. The exporter places the left end at X = 0 and the right end at X = 200 mm, then reopens the file and checks one solid, two coaxial cylindrical walls, bore and OD at both open ends, bounding dimensions and annular volume. The imported volume is **24,831.598210 mm³**, equivalent to 194.928 g at the study density. The STEP represents nominal geometry. Diameter tolerances and the blank's scope appear on the drawing. The file header uses a fixed timestamp for reproducibility.

The [single-link transfer shaft URDF](../../docs/physical_ai/transfer-shaft.urdf) contains nominal rigid-body inertial properties for the smooth hollow blank. Regenerate it with `python -m scripts.draw_transfer_shaft --urdf docs/physical_ai/transfer-shaft.urdf`. The link frame is at the center of the left end face with +X along the bore, matching the STEP solid. Mass is 0.194928046 kg and the center of mass is (0.100, 0, 0) m. About that center, Ixx = 1.40977534 × 10⁻⁵ and Iyy = Izz = 6.56809030 × 10⁻⁴ kg·m². Products of inertia are zero by symmetry. This inertial-only link has no visual or collision geometry. The STEP file retains the through bore for geometry workflows.

For a visual link, run `python -m scripts.draw_transfer_shaft --visual-urdf docs/physical_ai/transfer-shaft-visual.urdf`. Keep the [visual URDF](../../docs/physical_ai/transfer-shaft-visual.urdf) beside its [OBJ mesh](../../docs/physical_ai/transfer-shaft-visual.obj) so the relative reference resolves. Both use metres and the STEP left-end datum. The visual mesh connects the OD and bore walls with annular end faces. For the selected stock, 72 angular sectors yield 288 vertices and 576 triangles with less than 10 µm radial chord error. The link retains analytical mass and inertia and provides visual geometry only. For collision or precision geometry workflows use an appropriate separate representation.

For nominal interference screening, run `python -m scripts.draw_transfer_shaft --collision-urdf docs/physical_ai/transfer-shaft-collision.urdf`. The [collision URDF](../../docs/physical_ai/transfer-shaft-collision.urdf) uses the same analytical inertial properties and [visual OBJ](../../docs/physical_ai/transfer-shaft-visual.obj). On the shaft link, 72 overlapping tangential boxes cover the full 200 mm length. For a sector of half-angle h, bore radius r and outer radius R, its box spans radial coordinates r cos h through R and tangential coordinates ±R sin h. These intervals enclose every point of the nominal annular sector, including its boundaries. A 1 pm numerical allowance is applied to each transverse bound.

For the selected shaft, the largest **diametral OD overbuild is under 18.251 µm** and the **guaranteed open bore loses under 13.802 µm in diameter** (radial errors under 9.126 and 6.901 µm). This nominal rigid compound can report contact earlier than the STEP geometry. Manufacturing tolerance, rotating runout, elastic displacement and simulator collision margins require separate treatment. Use a simulator that supports multiple collision elements per link. Overlapping boxes can produce multiple contact points.

To bound collision approximation error, run `python -m scripts.draw_transfer_shaft --collision-urdf /tmp/transfer-shaft-fine.urdf --max-diametral-error-um 5`. The exporter selects the smallest multiple of four boxes that meets both diametral limits, including transverse padding. For the selected shaft, **140 boxes** give 4.831 µm OD overbuild and 3.651 µm bore reduction. With 136 boxes the OD error is 5.119 µm. The default export uses 72 boxes. The maximum configurable count is 4,096 to bound URDF size and simulator workload. Requests beyond this envelope return an error before writing output.

To cover the specified diameter tolerances, run `python -m scripts.draw_transfer_shaft --collision-urdf /tmp/transfer-shaft-material.urdf --manufacturing-envelope --max-diametral-error-um 5`. This combines the maximum manufactured OD of **19.212 mm** with the minimum manufactured bore of **14.400 mm** over the nominal 200 mm length. A 5 µm error limit generates 140 boxes. Their OD overbuild is 4.836 µm and bore reduction is 3.625 µm relative to this maximum-material annulus. Visual geometry and analytical inertia continue to describe the nominal shaft. This envelope covers diameter variation only. Runout, axis drift, length deviation and operational deflection require separate allowances.

For a bounded rigid shaft-center displacement, run `python -m scripts.draw_transfer_shaft --collision-urdf /tmp/transfer-shaft-shift.urdf --manufacturing-envelope --center-offset-um 50 --max-diametral-error-um 5`. The offset is the magnitude of transverse translation of the whole shaft relative to the nominal link frame. Any direction in the YZ plane is allowed. An offset of 50 µm expands the maximum OD by 100 µm and reduces the guaranteed bore diameter by 100 µm, giving **19.312 mm OD and 14.300 mm bore** before box approximation. The 140-box model reaches a 19.316861 mm circumscribed diameter and retains a 14.296400 mm inscribed bore. The nominal visual geometry and inertial frame stay at the design datum. The allowance covers parallel centerline translation over the span. Tilt, axial motion, and bending need their own geometry treatment.

Add `--midpoint-tilt-deg 0.05` to the manufacturing-envelope, 50 µm offset, 5 µm diametral-error command above to allow rigid tilt in any azimuth about the shaft midpoint. For half-length H, angle bound θ, manufactured outer radius R and bore radius r, the conservative outer radius is R + H sin θ, the guaranteed inner radius is r cos θ − H sin θ, and the axial half-extent is H + R sin θ. The final transverse translation expands and contracts the radial bounds by its specified magnitude. This accounts for rotated end rings extending beyond the nominal end planes. Before box approximation the example spans **19.486533 mm OD, 14.125462 mm bore and 200.016766 mm axial length**, centered at X = 100 mm. This rigid pose envelope assumes no axial center translation or deformation.

Add `--static-bow` to the collision export to cover the modeled 105 N static midspan load. For example, run `python -m scripts.draw_transfer_shaft --collision-urdf /tmp/loaded-shaft.urdf --manufacturing-envelope --center-offset-um 50 --midpoint-tilt-deg 0.05 --max-diametral-error-um 5 --static-bow`. The exporter reuses the transfer study's material and support stiffnesses and solves the selected 1.25× stock at all four manufactured diameter corners. The full-span centerline displacement bound is **19.939 µm** including support settlement. The simply supported beam's end-slope bound plus the support-chord slope gives 0.298259 mrad as a bound on section rotation. Rotating a cross-section about its center can move its outermost point by up to **2.866 µm**. The uniform radial allowance sums those two contributions. The axial allowance includes section rotation and the axial projection of bowed centerline displacement under installation tilt. The example before collision-box approximation spans 19.532140 mm OD, 14.079854 mm bore and 200.022531 mm axial length (rounded). This is a small-deflection static envelope with plane sections. Dynamic vibration, local contact deformation and axial extension require separate modeling.

After exporting the loaded URDF above, run `python -m scripts.draw_transfer_shaft --check-collision-fit /tmp/loaded-shaft.urdf --housing-bore-mm 19.7 --pin-diameter-mm 13.9 --radial-clearance-mm 0.08`. Diameters are the specified minimum housing ID and maximum pin OD. The checker reads each box's size and pose from the file and finds the smallest and largest radii occupied by the compound. In this case the circumscribed diameter is **19.537056 mm** and the guaranteed centered passage is **14.076309 mm**. After deducting 80 µm radial clearance, the housing margin is **+1.472 µm** and the pin margin **+8.155 µm**. Reducing the housing to 19.690 mm fails the outer interface. A 13.930 mm pin in the original housing fails the passage requirement. This test assumes straight coaxial cylindrical mates over the axial envelope. It reports radial budgets independently of insertion path, end stops and simulator-specific contact padding.

Add `--pocket-x-mm -0.100 200.120 --end-clearance-mm 0.080` to the loaded radial fit command to include stationary planar end stops in link coordinates. The axially extended boxes span −0.011265 to 200.011265 mm. At nominal installation the left and right gaps are 0.088735 and 0.108735 mm. After allowing 0.080 mm clearance at each end, admissible common shaft translation is **−0.008735 to +0.028735 mm** (rounded), positive toward the right. The JSON also supplies exact interval endpoints from the URDF decimal coordinates. It reports radial fit, nominal-position fit and fit after allowable translation separately. An interval can be feasible even when the nominal position fails. The check assumes parallel end planes and concentric cylindrical mates throughout the allowed stroke.

Add `--axial-step-mm 0.010 --axial-uncertainty-mm 0.005` to the loaded pocket example above for a 10 µm command increment and ±5 µm positioning error. The guaranteed command interval shrinks to **−3.735 to +23.735 µm**, leaving commands of 0, +10 and +20 µm. **+10 µm** maximizes the smaller end margin and retains 13.735 µm beyond the 80 µm requirement on either side under adverse error. The grid uses zero translation as its origin and accepts negative indices. Exact midpoint ties select the smaller signed index. The report distinguishes a short pocket, a pocket exhausted by positioning uncertainty, and a surviving continuous interval containing no grid point.

Add `--axial-stroke-mm -0.005 0.010` to the loaded positioning example to check every point of a coaxial stroke from −5 to +10 µm relative to the command. With ±5 µm tracking error, only the +10 µm grid command qualifies. Actual shaft translation ranges from 0 to +25 µm; the minimum-stroke left margin is +8.735 µm and the maximum-stroke right margin is **+3.735 µm** beyond the 80 µm end requirement. Because the two planar end gaps vary linearly with translation, the endpoints bound the continuous stroke. The report identifies when the stroke exceeds the space remaining after uncertainty and when an admissible stroke fits only between grid commands. The two stroke offsets can have either sign and need to be supplied in ascending order.

Use `--size-end-relief` with `--axial-stroke-mm -0.020 0.030` in the loaded pocket example to size outward end-stop adjustments. The original pocket cannot carry this stroke with ±5 µm positioning error and a 10 µm command grid. Keeping the right stop fixed requires **26.265282 µm left relief** at a −10 µm command. Keeping the left stop fixed requires the same right relief at +20 µm. The minimum-total alternative uses a zero command with 16.265282 µm left and 6.265282 µm right relief, **22.530564 µm total** (rounded). Among equal totals the solver minimizes the larger adjustment, then chooses the lower signed command on a tie. Exact model dimensions are included for boundary replay. Outward relief changes only the end-plane coordinates; a failed radial fit remains failed.

For discrete machining, add `--relief-step-mm 0.005 --max-left-relief-mm 0.020 --max-right-relief-mm 0.015` to the loaded `--size-end-relief` example above. With a 10 µm positioning grid and 5 µm machining increments, the minimum total is **30 µm**, comprising 20 µm left and 10 µm right at zero command. Limiting both ends to 15 µm leaves no feasible combination. The exact integer solver checks the machining and command grids together. It minimizes total outward adjustment, breaks ties in favor of less left-side machining and then selects the lowest feasible command-grid index. Binary searches and integer floor sums avoid enumerating every machining step. The unquantized diagnostic remains available for comparison.

For independent symmetric cut errors, add `--left-cut-error-mm 0.002 --right-cut-error-mm 0.001` to the loaded quantized example. Use `--max-left-relief-mm 0.022 --max-right-relief-mm 0.011` as actual material-removal caps. At zero command, nominal cuts of **20 µm left and 10 µm right** yield 18–22 and 9–11 µm actual relief. The smaller values satisfy the full stroke and tracking requirement, and the larger values meet their respective caps. An untouched end has zero relief and incurs zero machining error. The optimizer distinguishes the four active/untouched combinations before minimizing total commanded removal. The input bounds describe process capability supplied by the designer.

Specify `--left-plane-tolerance-mm 0.003 --right-plane-tolerance-mm 0.004` for independent location errors on the original pocket ends. The left plane moves inward from −0.100 to −0.097 mm and the right from 200.120 to 200.116 mm in the limiting case. For the loaded shaft, nominal left/right gaps of 88.735/108.735 µm become **85.735/104.735 µm** at zero translation. The report gives both sets as exact values. Command, stroke and relief checks use the inward corner, including any separately specified tracking and machining errors. With the −20/+30 µm stroke, 10 µm command grid, ±5 µm tracking error and 5 µm machining steps, omitting relief caps and cut errors yields minimum nominal removal of 35 µm. One solution is a 35 µm right cut at a +20 µm command. The plane bounds describe original pocket location; apply separate cut errors only for additional uncertainty in removing material.

Add `--housing-diameter-tolerance-mm 0.005 --pin-diameter-tolerance-mm 0.010` to the loaded fit command to interpret 19.700 and 13.900 mm as nominal diameters with independent symmetric half-widths. Worst material gives a 19.695 mm housing bore and a 13.910 mm pin. At 80 µm required radial clearance, nominal margins of +1.472 and +8.155 µm become **−1.028 µm housing and +3.155 µm pin**. The housing governs and blocks combined radial/axial acceptance. To retain the specified clearance with these tolerances the nominal housing bore must be at least 19.70205648623235 mm and nominal pin diameter at most 13.90630948802774 mm. For example, 19.703 mm and 13.906 mm satisfy both limits. If tolerances are omitted, the original supplied diameters remain the assessment inputs.

For independently located parallel mating axes, add `--housing-axis-offset-mm 0.003 --pin-axis-offset-mm 0.002` to the loaded diameter-tolerance check. Each value is the maximum radial distance of that mating axis from the URDF link datum, in any transverse direction. Housing displacement consumes only the housing radial margin, and pin displacement only the bore margin. The model already includes shaft motion specified during collision export (for example, `--center-offset-um 50`). Enter only additional mating-axis displacement here. Duplicating a shared shaft-to-mate measurement would count it twice.

With 19.703 ± 0.005 mm housing, 13.906 ± 0.010 mm pin and 80 µm required clearance, the worst concentric margins are +0.472 and +0.155 µm. Independent axis offsets of 3 and 2 µm change them to **−2.528 and −1.845 µm**. Using 19.709 mm nominal housing and 13.902 mm nominal pin satisfies both requirements. This radial model covers parallel axis offsets over the full occupied length.

### Tilted housing and pin axes during axial travel

Generate the loaded collision shaft, then check two independently inclined, axially long cylindrical mates. Both angles are maximum magnitudes about the specified X datum. The radial axis offsets, if supplied, apply at that datum.

```sh
python -m scripts.draw_transfer_shaft --collision-urdf /tmp/loaded-shaft.urdf --manufacturing-envelope --center-offset-um 50 --midpoint-tilt-deg .05 --max-diametral-error-um 5 --static-bow
python -m scripts.draw_transfer_shaft --check-collision-fit /tmp/loaded-shaft.urdf --housing-bore-mm 19.72 --pin-diameter-mm 13.89 --radial-clearance-mm .08 --housing-axis-tilt-deg .002 --pin-axis-tilt-deg .003 --mating-axis-pivot-x-mm 100 --pocket-x-mm -1 201 --axial-stroke-mm -.1 .1 --axial-uncertainty-mm .05
```

The 101 mm maximum lever includes every translation allowed by the original pocket, the zero command with its stroke and error, and each proposed relief command with the same stroke and error. The common radial sizing bounds cover this entire envelope. A design limited to a shorter travel can have more clearance. With the stated 80 µm clearance in planes normal to shaft X, the housing requires at least 19.704108 mm nominal bore and the pin permits up to 13.905732 mm nominal diameter (rounded inward here). At lever length *L* the axis shifts by at most *L* tan θ. The housing ellipse contains its nominal circular section, while the pin ellipse has maximum radius *r*/cos θ. The pocket end planes stay perpendicular to X. Check finite ends, tilted end stops and insertion separately. Axial relief also requires a passing radial check.

Use the same loaded shaft and pocket to size the two installation angles independently. Here the bore and pin also have diameter tolerances and offsets at the 100 mm pivot.

```sh
python -m scripts.draw_transfer_shaft --check-collision-fit /tmp/loaded-shaft.urdf --housing-bore-mm 19.72 --pin-diameter-mm 13.89 --radial-clearance-mm .08 --housing-axis-offset-mm .003 --pin-axis-offset-mm .002 --housing-diameter-tolerance-mm .005 --pin-diameter-tolerance-mm .01 --mating-axis-pivot-x-mm 100 --size-mating-axis-tilts --pocket-x-mm -1 201 --axial-stroke-mm -.1 .1 --axial-uncertainty-mm .05
```

The housing permits 0.00338768° and the pin 0.00349148° (rounded down). At zero tilt the respective clearance margins are 5.972 and 6.155 µm. Each result under `mating_axis_tilt.sizing` gives the largest passing floating-point angle and the next angle that fails the same clearance calculation. A null maximum with a negative zero-tilt margin identifies an interface requiring more radial space even when aligned. These limits apply to the stated cylindrical geometry, envelope and travel.

### Choosing a common mounting datum

On the loaded-shaft sizing command above, replace `--mating-axis-pivot-x-mm 100` with `--mating-axis-pivot-x-mm 20 --mating-pivot-window-mm 75 90`. For a swept extent from −1 to 201 mm, the unconstrained midpoint is 100 mm. The closest permitted mounting location is 90 mm. Moving the datum there shortens the maximum lever from 181 to 111 mm and increases the housing/pin angle limits from 0.00189036°/0.00194829° to 0.00308249°/0.00317693° (rounded down). The comparison assumes the specified radial offset tolerances can be held physically at the new mounting datum. Redefining coordinates alone leaves the installed geometry unchanged. The original fit verdict still describes the supplied 20 mm pivot.

To locate a datum for a specified angular requirement, use the loaded-shaft sizing command above with `--mating-pivot-window-mm 0 200 --housing-axis-tilt-deg .003 --pin-axis-tilt-deg .003 --size-mating-pivot-interval`. With the 80 µm clearance and specified offsets, the housing accepts X from 86.948 to 113.052 mm and governs the common interval. The pin accepts 83.454 to 116.546 mm (bounds rounded inward). The report gives full-precision endpoints for each interface and names any interface that fails even at the best permitted pivot. The same end-position, stroke, axis offset and diameter assumptions used for the forward check apply throughout.

Add `--pivot-location-tolerance-mm 2 --pivot-grid-step-mm 5 --pivot-grid-origin-mm 2` to the 0.003° common-pivot study. The permitted nominal interval shrinks to 88.948–111.052 mm (rounded inward). Index 18 through 21 gives four available locations at 92, 97, 102 and 107 mm. X=102 mm minimizes the maximum lever including ±2 mm mounting error. Its worst lever is 105 mm, allowing 0.00325863° housing tilt and 0.00335847° pin tilt. A tie selects the smaller X. The location tolerance applies along the shaft axis, independently of the radial mating offsets. Grid arithmetic uses the decimal input dimensions and the verified common interval.

If a cable channel occupies X from 100 to 104 mm, append `--pivot-keepout-mm 100 104` to the preceding 5 mm grid example. The 102 mm mounting location drops out. The remaining indices are 18–19 and 21, corresponding to 92, 97 and 107 mm. The preferred location shifts to 97 mm, with a 106 mm worst lever. Repeat the option for additional exclusions. Each closed interval excludes every grid point whose ±2 mm axial location zone touches or enters it. The keep-out applies to the pivot location. A mount with finite axial width needs the corresponding allowance in its exclusion coordinates.

To include the axial width of a bracket, add `--pivot-bracket-overhangs-mm 1 3` to the 100–104 mm cable-channel case. The bracket extends 1 mm towards decreasing X and 3 mm towards increasing X. Only the 92 mm grid point remains. Its possible occupied extent is 89–97 mm after ±2 mm installation error, leaving 3 mm to the channel. The bracket may touch a physical window boundary. Contact with a closed keep-out excludes a candidate. The two overhangs apply to the mounting geometry alone. Compute the required tilt interval and worst angular lever at the actual pivot.

A technician requiring 3 mm of axial access can add `--pivot-service-clearance-mm 3` to the preceding bracket command. X=92 mm still passes. Its worst physical gap to the cable channel is exactly 3 mm, giving 0 mm residual clearance. A 3.001 mm requirement removes the last mounting point. The same minimum applies to both window ends and every keep-out after axial location error and the bracket footprint are included. Equality passes for a positive required clearance. At zero required clearance a bracket may touch a window end, while contact with a closed keep-out remains excluded.

Append `--size-pivot-service-clearance` to the 3.001 mm service case to calculate what the assembly can accommodate. On the specified grid the maximum is **3 mm at X=92 mm**, governed by the cable channel. The requested 3.001 mm still fails. For each open span between obstructions, the calculation checks the grid points nearest the location that balances the two physical gaps, subject to the tilt-qualified pivot interval. Ties favor the smaller worst shaft lever and then smaller X. The result also reports exact decimal-input clearance as a fraction for boundary replay.

Alternatively, retain the requested 3.001 mm service gap and add `--size-pivot-location-tolerance`. At X=92 mm the largest symmetric mounting tolerance accepted by the forward model is **±1.999 mm**. The original ±2 mm specification still fails. Sizing tests all eligible grid locations through the existing interval checks and replays the next larger representable tolerance, 1.9990000000000003 mm, which excludes the final grid point. The input dimensions use decimal millimetres. With zero service gap, physical contact with a closed keep-out still fails, so the largest accepted input can be immediately below the contact threshold.

For a shop offering ±1.5, ±1.75 and ±2 mm axial location tolerances, append `--pivot-shop-tolerances-mm 1.5 1.75 2` to the 3.001 mm service-gap case. The loosest passing option is **±1.75 mm at X=92 mm**. Its worst bracket edge reaches X=96.75 mm, leaving 3.25 mm to the channel and 0.249 mm above the requirement. The ±2 mm option fails. Each distinct offered half-width is replayed on the mounting grid and reports its available location count. A null selection means no offered tolerance passed. Selection uses dimensional feasibility alone.

The selected shop option includes `service_gap_verification`. In the ±1.75 mm case the limiting error is **+1.75 mm**, placing the pivot at X=93.75 mm and the bracket between 92.75 and 96.75 mm. The first channel edge is at X=100 mm, so the reported 3.25 mm gap leaves 0.249 mm above the 3.001 mm requirement. The report retains every boundary and signed error attaining the same minimum.

For a bracket with nominal 1/3 mm overhangs, append `--pivot-overhang-oversize-mm .1 .3` to the preceding shop selection. Actual overhangs may reach 1.1 mm to the left and 3.3 mm to the right. The ±1.75 mm shop option now leaves only 2.95 mm to the channel. The selected ±1.5 mm option at X=92 mm leaves 3.2 mm, or 0.199 mm above the required 3.001 mm. At the limiting +1.5 mm mounting error, the maximum-material bracket spans X=92.4–96.8 mm. These manufacturing allowances enlarge the bracket outward from its pivot independently of axial installation error. They also apply to the inverse service-gap and location-tolerance calculations.

If the 100–104 mm cable channel can shift axially by ±0.25 mm, add `--pivot-keepout-tolerances-mm .25` to the maximum-material bracket case and use `--pivot-shop-tolerances-mm 1.25 1.5 1.75 2`. The ±1.5 mm mounting option now leaves only 2.95 mm. The ±1.25 mm option passes at X=92 mm. A +1.25 mm bracket error and −0.25 mm channel shift put the bracket edge at X=96.55 mm and the actual channel at 99.75–103.75 mm, giving 3.2 mm of clearance. Supply one symmetric location half-width per channel in input order. The model translates each channel rigidly along X and evaluates independent placements. Its union of occupied positions spans 99.75–104.25 mm for this example.

Append `--size-shop-keepout-tolerances` to size the channel location tolerance at the selected X=92 mm mount with ±1.25 mm bracket installation error. The nominal 100–104 mm channel may shift by **±0.449 mm**. Its left edge governs at X=99.551 mm when the bracket edge reaches X=96.55 mm, giving exactly 3.001 mm. The next larger representable input, 0.44900000000000007 mm, fails the forward check. Each channel is sized independently at that same bracket location. These limits apply to spacing from the bracket and assume independently translating channels.

Compare available manufacturing options jointly by appending `--pivot-channel-shop-tolerances-mm .1 .25 .4 .5` to the preceding shop and channel example. Each trial assigns the same channel tolerance magnitude to every channel while allowing their actual offsets to vary independently. Two of the 16 offered pairs are nondominated at X=92 mm. One combines a ±1.25 mm bracket tolerance with ±0.4 mm channels. The other allows ±1.5 mm at the bracket and ±0.1 mm at the channels. The frontier maximizes both allowable half-widths. Each pair is evaluated at its own best available mount. The separate shop selection continues to use the original per-channel location specification.

Every passing pair includes a `service_gap_verification` at its recommended mount. For the ±1.25/±0.4 mm bracket/channel choice, opposite shifts put the bracket edge at 96.55 mm and the channel edge at 99.60 mm. Its 3.05 mm minimum gap leaves **0.049 mm** above the 3.001 mm requirement. The ±1.5/±0.1 mm choice puts those edges at 96.8 and 99.9 mm, leaving **0.099 mm**. The channel's left edge governs both pairs. The second choice therefore offers 0.050 mm more modeled service clearance if the channel can be installed to ±0.1 mm.

Add `--shop-additional-service-margin-mm .075` to repeat the joint catalog comparison at a total required gap of 3.076 mm. The original frontier still appears at the base 3.001 mm requirement. With the extra margin the new frontier contains bracket/channel tolerances ±1.25/±0.25 mm and ±1.5/±0.1 mm. Both select X=92 mm. Their physical gaps are 3.200 and 3.100 mm respectively, leaving 0.124 and 0.024 mm beyond the higher requirement. The ±1.25/±0.4 mm pair drops out. Every pair searches the mounting grid again, so an alternative grid location can qualify even when the baseline mount fails.

Use `--size-shop-additional-margin` to size the extra service margin separately for each catalog pair, relative to the base 3.001 mm requirement. The calculation considers every permitted grid position. For the original frontier, ±1.25/±0.4 mm supports at most **0.049 mm** extra, and ±1.5/±0.1 mm supports **0.099 mm** extra. X=92 mm and the first channel govern both. The forward check reports how many positions still pass at the maximum and at the next larger numerical input. For a pair that misses the base clearance, the report gives its shortfall when a physically unobstructed mount exists.

Each passing pair reports `angular_alignment` at the same recommended mount as its service-gap witness. The loaded X=92 mm choices illustrate a trade-off. With ±1.25/±0.4 mm bracket/channel tolerances, the 0.049 mm service reserve accompanies 0.00010346° housing headroom above the 0.003° tilt requirement. The ±1.5/±0.1 mm pair offers 0.099 mm service reserve and 0.00009644° housing headroom. The housing governs both. The angular screen covers both extremes of axial mounting error and the supplied shaft collision envelope. When maximum-extra-margin sizing chooses another mount, its own angular result appears under `additional_margin_sizing`.

For a drawing requiring 0.0001° additional angular headroom at both interfaces, append `--shop-angular-headroom-deg .0001`. At the 3.001 mm service requirement, the remaining nondominated choice is ±1.25/±0.4 mm at X=92 mm. With `--shop-additional-service-margin-mm .075` as well, ±1.25/±0.25 mm at X=92 mm meets the 3.076 mm requirement. The ±1.5 mm bracket tolerance falls short of the angular target in both cases. For each pair the grid point closest to the swept midpoint minimizes the worst lever, and thus maximizes angular capacity among the mounts meeting that service requirement. The output retains the original service-only frontier for comparison.

Combine `--size-shop-additional-margin` and `--shop-angular-headroom-deg .0001` to size the largest additional service margin attainable with the required angular capacity. Each clearance trial chooses the shortest-lever mount that still fits, then checks both mating interfaces at that mount. In the loaded example the ±1.25/±0.4 mm option supports 0.049 mm extra at X=92 mm. The ±1.5/±0.1 mm option has no aligned solution at the base gap despite allowing 0.099 mm extra when alignment reserve is omitted. The constrained result records its own position, angular and physical-gap witnesses, and the verdict for the next larger representable extra clearance.

The aligned maximum-margin result also checks axial registration of the mounting grid. The grid index stays fixed while its origin shifts relative to the pocket, shaft datum and channels. The previously specified shop tolerance still applies independently. At X=92 mm, the ±1.25/±0.4 mm pair uses its entire 0.049 mm extra clearance. The origin can shift 0.123053 mm toward decreasing X before the housing's required angular headroom governs. Any positive shift reduces the channel gap below 3.050 mm, so the two-sided registration allowance at this operating point is zero. The directional records give the largest supported shift magnitude and the boundary that fails at the next numerical input.

Reserve a symmetric ±0.05 mm manufacturing datum error with `--shop-grid-origin-tolerance-mm .05` in the combined shop study. Each pair retains its quoted bracket tolerance. The positive limiting displacement for a ±1.25 mm bracket tolerance is now +1.25 mm at installation plus +0.05 mm datum shift. With the 0.0001° angular headroom requirement, ±1.25/±0.40 mm now misses the 3.001 mm base clearance by 0.001 mm. The nondominated qualifying pair is ±1.25/±0.25 mm at X=92 mm. It supports 0.149 mm extra service clearance beyond the 3.001 mm requirement after both axial errors are included. Any reported `grid_origin_allowance` is additional shift capacity beyond this reserved datum error. The option applies to the joint catalog comparison and its sizing results.

Add `--size-shop-grid-origin-tolerance` to size the **total** symmetric grid datum tolerance at the specified service gap for each pair. Each trial retains the shop half-width and reselects the best service-qualified index for angular alignment. At 3.001 mm minimum gap and 0.0001° extra angular headroom, the ±1.25/±0.4 mm pair permits ±0.049 mm of datum error at X=92 mm. The next larger input loses the required service gap. The ±1.25/±0.25 mm pair permits ±0.123053 mm at the same index, with angular headroom governing. A supplied 0.05 mm reserve is checked separately and is already included within these total allowances. For a raised service requirement, the comparison reports a separate datum allowance at that clearance.

The same inverse run reports `datum_frontier`. It retains every catalog pair for which improving an offered bracket, channel or datum half-width would require tightening at least one other. With the preceding 3.001 mm service and 0.0001° angular targets, the two options at X=92 mm have bracket/channel/datum half-widths of **1.25/0.40/0.049 mm** or **1.25/0.25/0.123053 mm** (rounded inward). Reducing the channel allowance further to 0.10 mm gives no additional datum capacity because angular alignment already governs. The frontier describes design capacity, so it also includes the first option when the separately specified ±0.05 mm datum reserve would fail. Every entry records the mount chosen at its maximum datum allowance.

Use `--shop-datum-grades-mm .025 .05 .1 .15` when the drawing must use an available registration grade. The same 3.001 mm and 0.0001° requirements give two verified drawing alternatives at X=92 mm. Bracket/channel/datum half-widths **1.25/0.40/0.025 mm** give a 3.025 mm service gap and 0.000102756° angular headroom. **1.25/0.25/0.10 mm** give a 3.100 mm gap and 0.000100647° headroom. The software chooses the loosest offered datum grade within each pair's continuous limit and repeats the placement, gap and alignment checks at that grade. The continuous capacities remain available under `datum_frontier`, alongside the discrete `datum_grade_frontier`.

With `--shop-grid-origin-tolerance-mm .05` and the offered datum grades above, `with_reserved_datum.datum_grade_frontier` retains the ±1.25/±0.25/±0.10 mm bracket/channel/datum alternative at X=92 mm. Its 3.100 mm gap and 0.000100647° angular headroom were verified at the full ±0.10 mm grade. The ±0.025 mm grade remains in the unfiltered capability comparison and covers only half the requested ±0.05 mm registration range. A grade equal to the requested half-width qualifies.

For each bracket/channel pair, `first_rejected_datum_grade` diagnoses the next offered grade above the accepted one (or the smallest offer when none qualify). At ±1.25/±0.4 mm, the ±0.05 mm grade misses the required gap by 0.001 mm even at the best unobstructed grid location. At ±1.25/±0.25 mm, the ±0.15 mm grade leaves 0.049 mm above the gap requirement, but misses the housing angular requirement by 0.000000757°. The governing lever in that case occurs at X=90.6 mm, with −1.25 mm installation and −0.15 mm datum shifts. The angular margin and service margin have separate witnesses and units. The accepted ±0.10 mm grade covers the specified ±0.05 mm registration range with 0.05 mm spare.

For each first rejected offered grade, `nearest_single_changes` holds that grade fixed and compares offered changes to either bracket or channel tolerance. The candidates use the smallest absolute tightening in millimetres and retain ties. In the loaded ±1.25/±0.40 mm pair, the ±0.05 mm datum grade fails by 0.001 mm. Tightening just the channel to ±0.25 mm restores that grade at X=92 mm. The replay gives a 3.150 mm gap, or 0.149 mm above the requirement. The rejected ±0.15 mm grade of the ±1.25/±0.25 mm pair has no single offered change that meets the angular requirement. A grade below the requested registration reserve also cannot recover at fixed grade.

When a single tolerance change cannot recover a rejected grade, the same report checks joint tightenings. For example, use `--shop-datum-grades-mm .05 .1 .15`, keeping the ±0.05 mm reserve. The ±1.50/±0.40 mm bracket/channel pair cannot accept the ±0.05 mm datum grade by changing either tolerance alone. Changing both to ±1.25/±0.25 mm recovers that grade at X=92 mm with a verified 3.150 mm gap. The report lists each cut (0.25 and 0.15 mm) and minimizes their sum (0.40 mm) over the offered options, retaining equal-cost alternatives. The ranking uses dimensional changes alone. Manufacturing prices are unknown.

To compare drawing revisions, rerun the loaded example with `--pivot-shop-tolerances-mm 1.2 1.3 1.4 --pivot-channel-shop-tolerances-mm .34 .4 --shop-datum-grades-mm .05`. For the rejected ±1.40/±0.40 mm bracket/channel pair, the fewest-edit repair tightens the bracket to ±1.20 mm, a 0.20 mm change that leaves 3.050 mm clearance. A ±1.30 mm bracket and ±0.34 mm channel minimize the total change at 0.16 mm. That pair leaves 3.010 mm clearance. Both pass the 3.001 mm and 0.0001° requirements at X=92 mm. The second option saves 0.04 mm of summed tightening and changes two drawing dimensions. `recovery_objectives` retains ties for either objective.

A third objective limits the largest change on any one dimension. Add 1.31 mm to the bracket catalog and 0.31 mm to the channel catalog in the preceding revision comparison. Changing ±1.40/±0.40 mm to ±1.31/±0.31 mm limits each reduction to 0.09 mm, for a total of 0.18 mm. Its X=92 mm mount gives 3.030 mm service clearance at the ±0.05 mm datum grade. The minimum-total option, ±1.30/±0.34 mm, requires a larger individual change of 0.10 mm but a smaller sum of 0.16 mm. The one-edit option still requires a 0.20 mm change. All ties for the minimum largest change appear under `minimum_largest_options`.

Use `--shop-revision-caps-mm .09 .09` when neither the bracket nor the channel drawing may tighten by more than 0.09 mm. In the preceding ±1.40/±0.40 mm example, the unrestricted single-edit and minimum-total repairs exceed the bracket cap. The permitted ±1.31/±0.31 mm repair uses exactly 0.09 mm on each dimension and yields 3.030 mm gap at X=92 mm. The `with_tightening_caps` comparison evaluates the entire offered catalog inside the two inclusive limits, retains the rejected datum grade and reports the same three objectives as the unrestricted comparison. A zero cap fixes that dimension.

With `--shop-revision-caps-mm .08 .08` the ±1.40/±0.40 mm drawing has no permitted repair at the ±0.05 mm datum grade. `cap_relaxation` minimizes the sum of increases to the two existing caps, preserving the fixed grade, angular requirement and service gap. Two alternatives tie at 0.02 mm total. Raising only the bracket cap to 0.10 mm admits ±1.30/±0.34 mm (3.010 mm gap). Raising both caps to 0.09 mm admits ±1.31/±0.31 mm (3.030 mm gap). Each alternative includes its own verified mount and margins. If the offered catalog cannot meet the grade even without caps, the result reports no feasible relaxation.

The two 0.02 mm cap relaxations trade service clearance against housing alignment. The ±1.30/±0.34 mm drawing has 0.009 mm remaining above the 3.001 mm service requirement and 0.000000648° above the requested angular headroom. The ±1.31/±0.31 mm drawing has 0.029 mm and 0.000000367° respectively. Both receive a nondominated label because each improves a different margin. Each tied repair retains its verification record. A repair is dominated only when another repair with the same minimum cap increase matches or improves both residuals and improves at least one.

For each verified grade, `axis_drift_reserve_mm` expresses the remaining angular allowance as lateral motion of the mating axis at its most distant swept axial station. For lever *L*, the signed value is *L* [tan(maximum supported tilt) − tan(required tilt plus angular headroom)]. In the two tied repairs, the housing lever is 110.35 mm for the ±1.30/±0.34 mm drawing and 110.36 mm for ±1.31/±0.31 mm. The housing drift reserves are only **1.247 nm** and **0.706 nm**, respectively. These are geometric model outputs. The pin's angular limit already includes its inclined cross-section; the drift conversion describes axis motion alone. Qualifying a separate machining offset requires replay with that offset, including the physical radial clearance requirement.

To test a separate lateral housing registration error, add its radial bound to the existing total `--housing-axis-offset-mm` input. In the preceding cap-relaxation study, change 0.003 to 0.003001 mm, adding an illustrative 1 nm while keeping the pin offset fixed. Each interface now reports `radial_fit_at_required_tilt` at its worst installation lever and required tilt including angular headroom. At 0.0031° the ±1.30/±0.34 mm drawing has 0.0800002473 mm available against the 0.080 mm radial clearance requirement. The ±1.31/±0.31 mm drawing has 0.0799997063 mm available and fails by 0.294 nm. The model includes adverse diameter tolerance, total offset, lever drift and projected pin radius. Use the total offset once. This is a numerical sensitivity example.

A 1 µm lateral offset increase is large enough to require new mating diameters in this model. Replay the worst station of the ±1.30/±0.34 mm drawing (actual pivot X=90.65 mm, lever 110.35 mm) against the loaded collision shaft:

```sh
python -m scripts.draw_transfer_shaft --check-collision-fit /tmp/loaded-shaft.urdf --housing-bore-mm 19.72 --pin-diameter-mm 13.89 --housing-diameter-tolerance-mm .005 --pin-diameter-tolerance-mm .01 --housing-axis-offset-mm .004 --pin-axis-offset-mm .003 --radial-clearance-mm .08 --mating-axis-pivot-x-mm 90.65 --pocket-x-mm -1 201 --housing-axis-tilt-deg .0031000000000000003 --pin-axis-tilt-deg .0031000000000000003
```

Both offsets increase by 0.001 mm from the earlier 0.003/0.002 mm inputs. The housing requires **+1.997506 µm** and the pin **−1.631552 µm**, rounded outward. Replacing the two nominal diameters with **19.721998 and 13.888368 mm** passes at this station. For radial deficit *d*, the required bore increase is 2*d* and the pin reduction is 2*d* cos θ because the inclined pin projects a radius enlarged by 1/cos θ. `diameter_fit.corrections` gives the smallest passing representable changes and forward residuals at the given pivot. The same calculation appears in each assessed shop interface at its full required tilt. A drawing revision still needs checks at the original assembly and service load cases.

For available diameter changes in 1 µm increments, use the preceding loaded-shaft command with `--mating-axis-pivot-x-mm 92 --diameter-pivot-tolerance-mm 1.35 --diameter-repair-step-mm .001`. The half-width combines the ±1.30 mm bracket and ±0.05 mm datum errors for this drawing. The first passing increments give a **19.722 mm bore** and a **13.888 mm pin**, each two steps from its input nominal. At X=90.65 and 93.35 mm the housing radial margins are respectively 0.001247 and 0.147331 µm; the pin margins are 0.184224 and 0.330308 µm. One step on either part fails. The grid is anchored to each original nominal diameter, and tolerances stay fixed. The two endpoint checks cover intermediate pivots because the worst axial lever is the maximum distance to either end of the swept shaft.

Append `--diameter-repair-reserve-mm .005` to the 1 µm diameter-grid example to compare repairs at 0.080 and 0.085 mm required radial clearance. Both interfaces need ten additional 1 µm diameter increments beyond the two-step baseline: the 19.732 mm housing bore and 13.878 mm pin use twelve steps apiece from the original drawing. At X=90.65/93.35 mm, the housing has 0.001247/0.147331 µm remaining above **0.085 mm**, and the pin has 0.184224/0.330308 µm remaining. These residuals exclude the deliberately reserved 5 µm. The baseline and raised-target interface records include the preceding grid increment so the minimum choice can be checked.

### Static bending of the mating pin after clearance repair

Append `--pin-bending 100 150 200` to the 1 µm grid / 5 µm reserve example, retaining `--pin-diameter-tolerance-mm .01`. These illustrative pin inputs describe a separate 100 N transverse point load at midspan, a 150 mm simply supported span and a 200 GPa Young modulus. The shaft envelope still represents its own 105 N case. For the solid, uniform circular pin, the model evaluates the minimum manufactured diameter and uses the Euler–Bernoulli center-load solution with rigid supports.

| Pin condition | Minimum diameter (mm) | Peak bending stress (MPa) | Midspan deflection (µm) |
|---|---:|---:|---:|
| Original | 13.880 | 14.2844 | 19.2963 |
| Baseline shop repair | 13.878 | 14.2906 | 19.3075 |
| With 5 µm additional clearance | 13.868 | 14.3215 | 19.3632 |

The comparison quantifies stress and displacement changes for the stated load. Strength acceptance requires a material allowable. A loaded clearance calculation would also need the pin deflection direction and contact/support geometry.

Add `--pin-bending-limits 15 19.33` to screen against illustrative 15 MPa bending stress and 19.33 µm midpoint deflection limits. At 100 N the original and baseline-repaired pins pass, with allowable static loads of 100.17447 and 100.11675 N. The 5 µm clearance-reserve pin remains 0.67845 MPa below the stress limit but exceeds the displacement limit by 0.03321 µm. Its allowable load is 99.82849 N (rounded inward). Deflection governs all three cases. The two load bounds come from unit-load stress and displacement, so the calculation also reports a capacity for an unloaded pin. The bending verdict is independent of the radial-fit verdict.

With both bending limits specified, the same command also sizes the largest common additional radial clearance on the original diameter grid. The smallest passing nominal pin is **13.884 mm**. At its minimum manufactured diameter it deflects 19.32973 µm. The next grid size, 13.883 mm, deflects 19.33531 µm and exceeds the limit. At pivot locations 90.65 and 93.35 mm, the 13.884 mm pin leaves respectively 2.18422 and 2.33031 µm beyond the required 80 µm radial clearance. The **2.18422 µm common reserve** requires at least a **19.727 mm** nominal housing bore. The 19.726 mm bore misses that reserve by 0.18298 µm at the first endpoint.

Read `diameter_fit.shop_repair.solid_pin_bending.reserve_capacity` for the two pin checks and the housing replay. This inverse assumes the nominal pin may shrink and the housing bore may grow on the specified grid, with unchanged tolerances. Housing wall strength and an upper machining limit on bore diameter require separate checks.

To retain the full 5 µm radial reserve, the same example reports a support redesign under `reserved_repair.support_span_sizing`. For the 13.878 mm nominal pin (13.868 mm minimum), the largest passing binary64 support span is **149.91420035696441 mm**, a 0.085800 mm reduction from 150 mm. The next larger representable span violates the displacement limit. On a 0.1 mm drawing grid, specify **149.9 mm** maximum. Forward evaluation at this span gives 14.3120 MPa and 19.32451 µm under the 100 N midspan load. The geometric clearance calculation assumes the pin diameter stays fixed. This support redesign assumes rigid simple supports and a load centered between them. Include any spacing tolerance in the maximum installed span.

Append `--pin-span-drawing-mm .1 .05` to the 5 µm reserve example to specify 0.1 mm increments and ±0.05 mm installed spacing uncertainty. The largest qualifying nominal spacing is **149.8 mm**, giving installed spans from 149.75 to 149.85 mm. The next drawing size, 149.9 mm, can reach 149.95 mm and exceed the 19.33 µm displacement limit. The model requires a positive lower installed span and evaluates bending stress and deflection at both endpoints. With fixed diameter and midspan load, both quantities increase monotonically with span. The `drawing_grid` record under `support_span_sizing` provides the selected and next drawing sizes and identifies the limit each endpoint exceeds.

For a compliant mounting datum, append `--pin-support-stiffness-n-mm 100000` to the 100 N, 5 µm reserve and ±0.05 mm installation example. The value is the vertical stiffness of **each** support. Each carries 50 N and settles 0.500 µm. At the 150 mm design span the repaired pin bends 19.36321 µm relative to the supports, so its midpoint moves 19.86321 µm relative to the fixed datum. Equal settlement leaves bending stress unchanged. The allowable static load becomes 97.31560 N. Even the original pin fails the displacement limit at 150 mm, so shrinking its diameter cannot produce a passing reserve repair at that span.

With the repaired diameter retained, the maximum installed support span is 148.61031 mm (rounded). The largest passing drawing size is **148.5 ±0.05 mm**. A 148.6 mm nominal spacing can reach 148.65 mm and exceed the limit. The model assumes linear vertical springs of equal stiffness, free support rotation and a centered transverse force. At positive load, a displacement limit at or below the support settlement rules out every positive span.

To retain **148.6 ±0.05 mm**, append `--size-pin-support-at-mm 148.6 .05` to the 5 µm reserve example with its 100 N load and 15 MPa / 19.33 µm limits. At the upper installed span of 148.65 mm the pin leaves 0.48490735 µm for settlement. With a 50 N reaction at each end, both supports require at least **103,112.481 N/mm each** (rounded upward). The `installed_span_support_sizing` result replays the computed minimum at both installed endpoints and gives the displacement margin at the next lower representable stiffness. A zero-load case permits any positive stiffness. At positive load, if pin bending alone reaches the displacement limit, only ideal rigid supports meet it. If bending alone exceeds the displacement or stress limit, changing support stiffness cannot recover the design.

For unequal supports, supply left and right stiffness in that order, e.g. `--pin-support-stiffness-n-mm 100000 50000`. In the 100 N, 150 mm reserve-repaired pin example, each reaction is 50 N. The left support settles 0.500 µm and the right 1.000 µm. The line between the supports rotates +3.33333 µrad (positive when the right end moves farther downward). At the midpoint, its 0.750 µm mean settlement adds to 19.36321 µm of bending for a total displacement of **20.11321 µm** relative to the fixed datum. Reversing the supports changes the sign of the angle and preserves midpoint displacement and bending stress.

The 19.33 µm limit applies at midspan. The greatest displacement along the pin may occur off center with unequal stiffness. For these supports the midpoint limit allows 96.1060 N at 150 mm. At 100 N the span drawing grid selects **147.8 ±0.05 mm**. The separate `--size-pin-support-at-mm` calculation still sizes a replacement pair with equal stiffness.

With a left/right stiffness pair, `full_span_displacement` also reports the greatest downward displacement anywhere between the supports and its distance from the left end. On each half-span the fixed-datum displacement is the sum of the straight line through the settled supports and the cubic beam deflection. The maximum can move toward the softer support or reach the support itself.

Repeat the 150 mm unequal-support example with `--pin-bending-limits 15 20.1133`. The midpoint passes at **20.113208 µm**, but the full-span maximum reaches **20.113747 µm**, **75.323475 mm** from the left support. The separate `meets_midpoint_limit_everywhere` verdict is false. The existing load-capacity, support-span and diameter calculations retain the specified midpoint criterion.

The same left/right support example reports a separate **whole-span allowable load** in `reserved_repair.full_span_load_screen`. At 15 MPa and 20.1133 µm, midpoint displacement and bending stress permit 100.00045679 N. Requiring the displacement ceiling everywhere reduces the modeled allowable to **99.9977783316366 N**. The next representable load, 99.99777833163661 N, exceeds the whole-span displacement limit. A 100 N load therefore passes the midpoint check and fails the whole-span check. The calculation checks the continuous beam maximum at each trial load with fixed diameter, span and spring stiffnesses. The load bound also applies when the input study load is zero.

For a spacing drawing with separate left/right spring stiffnesses, `support_span_sizing.full_span_drawing_grid` screens bending stress and the maximum displacement anywhere on the pin. The original `drawing_grid` retains the midpoint criterion. Repeat the 5 µm reserve example with `--pin-support-stiffness-n-mm 100000 50000 --pin-span-drawing-mm .1 .05 --pin-bending-limits 15 20.133`. A midpoint check selects **150.0 ±0.05 mm**. At its 150.05 mm upper endpoint, the midpoint moves 20.132578 µm but the pin reaches 20.133116 µm off center. The whole-span check selects **149.9 ±0.05 mm**. At fixed normalized position and load, support settlement is independent of span and the bending component grows with span cubed, so the positive installed endpoints bound the interval.

At a fixed 150 mm span, the same 1 µm diameter grid and separate support stiffnesses also produce `solid_pin_bending.full_span_reserve_capacity`. Use `--pin-bending-limits 15 20.1133 --pin-support-stiffness-n-mm 100000 50000` at 100 N. The midpoint criterion permits a 13.878 mm nominal pin and 5.184224 µm additional radial reserve. Its peak displacement of 20.113747 µm exceeds the 20.1133 µm ceiling. The smallest passing **whole-span pin is 13.879 mm**, with a peak of 20.108163 µm. It permits **4.684224 µm** additional common reserve across the two pivot endpoints, with a minimum matching housing bore of 19.732 mm. The requested 5 µm reserve therefore requires a change to the fixed-span design.

Append `--pin-span-drawing-mm .1 .05` to the 150 mm, 20.1133 µm whole-span diameter example to include **±0.05 mm installed spacing uncertainty** in clearance sizing. The `installed_span_full_span_reserve_capacity` record holds the supplied 150 mm nominal spacing fixed. Its grid step applies to the separate spacing drawing study. At **150.0 ±0.05 mm**, the smallest passing nominal pin increases from 13.879 to **13.882 mm**. Peak displacements at 149.95 and 150.05 mm are 20.072090 and 20.110770 µm. A 13.881 mm pin passes at the shorter endpoint but reaches 20.116354 µm at the longer one. With a minimum matching bore of **19.729 mm**, the common additional radial reserve falls from 4.684224 µm at fixed span to **3.184224 µm** over the installed range. The replay includes the original pin, the selected size and its smaller grid neighbor.

The same CLI command reports a complete candidate in `solid_pin_bending.requested_reserve_design` when the support spacing may change. At **5 µm requested additional reserve**, use a **13.878 mm pin**, a **19.732 mm housing bore** and **149.9 ±0.05 mm support spacing**. At the longer installed span the peak is 20.094391 µm and the stress is 14.316771 MPa. The limiting radial fit is at the 90.65 mm pivot, where the housing has only 0.001247 µm beyond the requested clearance. These are calculated margins for the specified tolerance model. Both pivot replays and both span replays are retained in the output. A failed diameter or spacing check returns the affected constraint. For zero load the report uses the nearest positive feasible grid size to the supplied reference spacing, breaking ties toward the even grid index.

For that 5 µm design, `requested_reserve_design.additional_registration_budget` gives the extra mating-axis eccentricity available **after** consuming the requested reserve. Across both pivots, the housing can take another 0.001247 µm and the pin 0.184224 µm. The housing at 90.65 mm therefore limits a common increase in both installation offset bounds to **0.001247 µm**. Each interface also reports the maximum total offset rounded inward for direct replay. The increments represent independent transverse offsets relative to the shaft datum at the specified pivot.

To accommodate another **1 µm at each interface** while keeping the original 5 µm clearance reserve, rerun with `--diameter-repair-reserve-mm .006` at the original registration offsets. Each interface consumes radial reserve one-for-one with additional offset. The resulting nominal dimensions are **13.876 mm pin, 19.734 mm housing bore, 149.9 ±0.05 mm support spacing**. For a direct registration check of these dimensions, restore the 5 µm reserve and increase the housing and pin offset bounds from 0.004/0.003 mm to 0.005/0.004 mm.

For the 13.876 mm pin sized for the extra 1 µm registration error, `requested_reserve_design.installed_static_load_capacity` gives an allowable **100.03853064637818 N**, leaving **0.03853065 N** above the 100 N design load. At the shorter installed span (149.85 mm), the stress and whole-span displacement limits allow 100.23144051 N. The longer endpoint (149.95 mm) controls through displacement. The next representable load, 100.03853064637819 N, exceeds the displacement ceiling at that endpoint. These are static capacities for a centered transverse load and the stated vertical support stiffnesses.

To design for **1 N of additional static load**, append `--pin-load-reserve-n 1` to the 100 N example with the extra 1 µm registration allowance. The `load_reserved_design` record keeps the 13.876 mm pin and 19.734 mm bore and sizes the longest grid spacing that passes at 101 N. Select **149.4 ±0.05 mm**, a 0.5 mm reduction from the 100 N design. At 149.45 mm the 101 N peak displacement is 20.111715 µm, within the 20.1133 µm limit. The allowable load across both installed endpoints is 101.007961 N, giving 1.007961 N above design load. The next nominal spacing of 149.5 mm exceeds the displacement limit at its upper endpoint. The margin applies to the specified static transverse point load with unchanged support stiffnesses.

The same `--pin-load-reserve-n 1` run also sizes an alternative that retains the original **149.9 ±0.05 mm spacing** and 13.876 mm pin. In `load_reserved_support_design`, both supports are replaced by equal vertical springs. Each requires at least **89,422.375 N/mm** (rounded upward to 0.001 N/mm). At the longer installed span of 149.95 mm, the 101 N load leaves 0.564736 µm for support settlement. At the exact calculated stiffness, both span endpoints pass whole-pin displacement and bending stress. The next lower representable stiffness fails displacement at the longer span. This alternative assumes both supports can be specified to the same stiffness.

For a single-support retrofit, the same command reports `load_reserved_right_support_design`. Retain the original left support at **100,000 N/mm** and the baseline **149.9 ±0.05 mm** spacing. At 101 N the right support requires at least **80,876.291 N/mm** (rounded upward to 0.001 N/mm), replacing the original 50,000 N/mm support. The computed threshold passes both installed endpoints. At 149.95 mm, the peak is 75.05137 mm from the left support. The next lower representable right stiffness violates the whole-span displacement limit there. If even a rigid right support cannot compensate for the fixed left support or pin bending, the report returns an infeasible result.

Append `--pin-right-support-shortfall .05` if the supplier guarantees at least 95% of the replacement support's nominal stiffness. In the 101 N single-support retrofit, specify **85,132.938 N/mm nominal or greater** (rounded upward to 0.001 N/mm). The inverse uses the exact retained fraction at each candidate nominal rating. It replays the lowest guaranteed stiffness of the selected rating at 149.85 and 149.95 mm. The next smaller representable nominal rating fails at the longer span. The fractional allowance applies only to the replacement right support. The original left stiffness remains 100,000 N/mm.

For illustrative supplier grades, append `--pin-right-support-catalog 85000 86000 90000` to the same 101 N example with 5% stiffness shortfall. The 85,000 N/mm grade permits only 100.997546 N. Select **86,000 N/mm**, the lowest offered grade that passes both installed spans. Its guaranteed stiffness is 81,700 N/mm, giving 101.015824 N static capacity and **0.015824 N** headroom above the 101 N requirement. The 90,000 N/mm option permits 101.084927 N. Each catalog row includes the whole-span stress and displacement load screen at both installed endpoints. With no shortfall supplied, the screen uses each listed nominal rating directly.

If the retained left support may also fall short of its 100,000 N/mm nominal value, append `--pin-left-support-shortfall .05` to the catalog example. The screen uses **95,000 N/mm on the left** and 95% of each right-hand rating simultaneously. At a fixed position on the span, the two end settlements enter with nonnegative weights, so these simultaneous lower stiffnesses give the greatest modeled displacement. The 86,000 N/mm right-hand grade now permits only 100.949171 N. Select **90,000 N/mm**, which permits **101.018167 N** across 149.85 and 149.95 mm. This left-hand allowance applies to the catalog comparison. The continuous inverse sizing result retains its stated fixed-left assumption.

Each catalog grade also reports `left_shortfall_budget` for the 101 N requirement, holding the right support at its 5% supplier lower bound. The 85,000 N/mm grade fails even with the full nominal left stiffness. The 86,000 N/mm grade accepts approximately **1.2336104%** loss of left stiffness, and the 90,000 N/mm grade accepts approximately **6.2760728%**. Thus the 90,000 grade covers the specified 5% left allowance. The JSON gives the largest passing fractional input and replays both installed spans at that value and at the adjacent larger input. Percentage figures here are rounded for comparison.

Append `--pin-load-offsets-mm -10 0 10` to the 101 N catalog study to compare three transverse load locations measured from the installed midpoint, positive toward the right. At 149.95 mm installed span, the 90,000 N/mm right-hand grade with both supports at 95% of nominal gives peak displacements of **19.652314, 20.109683 and 19.662677 µm** respectively. The corresponding maximum bending stresses are 14.208848, 14.466197 and 14.208848 MPa. The off-center deflections differ because the two spring stiffnesses differ.

Each row in `specified_load_offsets.cases` reports the two support reactions, stress under the applied force, and the greatest displacement found from the endpoints and stationary points of both cubic beam segments. `lowest_passing_at_specified_offsets_n_mm` uses only the listed load positions at the two installed span endpoints. Include zero for a center-load check. Intermediate load positions and intermediate installed spacings are outside this discrete comparison.

Add `--pin-load-search-mm 10` to study all point-load positions within ±10 mm of midspan at each of the two installed spans. For the 90,000 N/mm right grade at 149.95 mm, a local numerical refinement finds **20.109698 µm** at a load offset of **+0.058594 mm**. The load's estimated critical position is distinct from the location of peak displacement along the pin. The `-10, 0, +10` discrete study gave 20.109683 µm at its largest sample.

For the continuous position check, divide the range into 64 equal intervals of width *h*. By beam reciprocity, displacement at any fixed observation point as a function of load position has curvature magnitude bounded by *FL/(4EI)*. This follows from the maximum bending moment of a unit point load. Spring settlements add an affine term. Linear interpolation therefore incurs at most *FLh²/(32EI)* displacement error, 0.000127354 µm here. Screening every grid location against the ceiling reduced by this allowance bounds all intermediate loads. Center loading maximizes bending stress and is on the grid. The example passes the 20.1133 µm ceiling throughout the position range. A sampled or refined violation is reported separately from an inconclusive upper bound. The certificate covers the two specified installed spans.

For a near-limit decision, add `--pin-load-refinements 32` and change the displacement ceiling to `--pin-bending-limits 15 20.10971` in the ±10 mm example. For the 90,000 N/mm grade at 149.95 mm, the initial grid is inconclusive. Bisecting **four** ambiguous intervals establishes a bounded pass for the complete load-position range. The shorter installed span passes without bisection. At each split the interpolation allowance falls by a factor of four, and a direct violation at the new midpoint is retained. A budget of one leaves unresolved intervals and returns `inconclusive`. The budget is per grade and installed span, with zero additional splits by default.

With the 20.10971 µm limit and ±10 mm search range, specify `--pin-right-support-catalog 85000 90000 95000`. With `--pin-load-refinements 1`, the 85,000 N/mm grade has a witnessed violation. The 90,000 N/mm grade is unresolved, and **95,000 N/mm** is the lowest grade verified across the load-position range at both installed span endpoints. With `--pin-load-refinements 32`, **90,000 N/mm** is verified and becomes the lowest qualifying grade. The `catalog.load_range_selection` record lists verified, unresolved, and failed grades. If no grade is verified, it distinguishes an exhausted search budget from a witnessed failure for every offered grade.

To limit total adaptive work across the catalog, run the preceding 85,000 / 90,000 / 95,000 N/mm example with `--pin-shared-refinements 5`. All grades receive the initial grid screen. Extra splits go to unresolved grades in ascending order until the lowest passing grade is verified or the budget runs out. The 85,000 grade already fails, and only the 149.95 mm endpoint of the 90,000 grade needs refinement. It uses **four of five splits** and qualifies, leaving one unused. With `--pin-shared-refinements 1`, 95,000 is verified and 90,000 remains unresolved. `load_range_selection.shared_refinement` records each allocation and the unused balance. A positive `--pin-load-refinements` supplied alongside the shared limit also caps splits at each endpoint. Initial uniform and numerical witness evaluations are outside the bisection budget.

For a grade verified over all searched load positions, `certified_range_displacement_margin.lower_bound_um` gives a conservative lower bound on the remaining displacement allowance at both installed spans. In the shared-budget example, the 90,000 N/mm grade retains at least **0.000005885 µm** against the 20.10971 µm ceiling. Its controlling interval is **0 to +0.078125 mm** at the 149.95 mm installed span. The 95,000 N/mm grade retains at least **0.0154487 µm**. The calculation uses an upward bound for stationary-point displacement, adds the interpolation allowance for each accepted interval and rounds the remaining margin down. The controlling interval belongs to the bound and need not contain the exact maximum. Unresolved grades and grades with a witnessed violation have no certified margin. These values describe the specified model and inputs.

To reserve **0.01 µm** of the 20.10971 µm ceiling for the continuous position study, append `--pin-range-margin-um .01` to the five-split example. The adjusted limit is approximately **20.09971 µm**. The 90,000 N/mm grade now has a witnessed displacement violation and **95,000 N/mm** becomes the lowest verified grade. It has at least 0.0154487 µm total clearance to the original displacement ceiling, including 0.0054487 µm beyond the requested margin. The solver subtracts the supplied binary64 inputs exactly before interpolation and refinement. The report includes that exact difference and a downward-rounded display value. Per-span search margins refer to the adjusted ceiling. The aggregate grade record gives both original-ceiling and excess margins. Center-load and discrete-offset comparisons retain their own limits.

For that 0.01 µm reserved-margin example, `range_capacity_bounds` brackets each grade's static load capacity over ±10 mm at both installed spans. The 95,000 N/mm grade carries at least **101.027387 N** under this model. Its upper capacity bound is **101.028011 N** (rounded outward), controlled by displacement at the 149.95 mm span. A numerical witness places the load +0.029297 mm from midspan. The 90,000 grade has bounds of 100.949272 to 100.949836 N, placing the requested 101 N outside its capacity.

The lower load bound uses an upper bound on whole-range displacement, including interpolation error. The upper load bound uses a lower bound on an observed peak. Both scale linearly for a static point load with fixed geometry and stiffnesses. The center-loaded maximum bending stress supplies an independent exact load ceiling. These bounds cover the continuous load-position range at the two installed span endpoints. They do not include dynamic amplification or intermediate installed spans.

Capacity bounds can tighten even while the 101 N verdict remains inconclusive. In the 20.10971 µm example (no extra displacement reserve), use `--pin-shared-refinements 0`, then 2 and 4. For the 90,000 N/mm grade, the guaranteed load rises from **100.999496348 N** to **100.999976068 N** after two splits, still below 101 N. After four splits it reaches **101.000029557 N** and covers the requirement. The upper bound is 101.000059690 N in all three runs. The lower bound covers the current set of accepted and unresolved intervals. Each child retains the tighter of its own interpolation bound and its parent's bound. Evaluated subdivision points are also eligible to tighten the upper capacity bound. A split does not guarantee a smaller bracket if another interval or witness remains controlling.

To narrow the capacity bracket after the 101 N load has passed, append `--pin-capacity-width-n .00001 --pin-load-refinements 32` to the 0.01 µm margin example, omitting the shared-budget flag. For the 95,000 N/mm grade, six additional bisections at each installed span reduce the capacity bracket to **101.028003436 to 101.028010289 N** (endpoints rounded outward). The computed width is about **0.000006852 N**, within the 0.00001 N target. One split per span leaves the width unresolved although the 101 N verdict still passes. Width requests use the existing bisection budgets. The solver preferentially splits the interval with the largest remaining displacement upper bound after it verifies the load. `range_capacity_bounds.width_status` reports the achieved precision independently of the qualification verdict.

When both objectives share a budget, the solver qualifies the two span endpoints of each candidate before spending any splits on capacity precision. Try the 85,000 / 90,000 / 95,000 N/mm example at 20.10971 µm with `--pin-shared-refinements 4 --pin-capacity-width-n .00001` and no additional displacement reserve. All four splits qualify the 90,000 grade at 149.95 mm. It becomes the lowest verified grade although its capacity width remains unresolved. Raising the shared budget to eight lets the search resume the same upper-span partition for two precision splits. The grade meets the width target and two splits remain unused. The allocation report labels each split as qualification or capacity precision.

To check an additional static overload, append `--pin-overload-factor 1.000275` to the 0.01 µm margin, three-grade example with zero bisection budget. The reference is the catalog qualification load of **101 N**, including the 1 N reserve above the 100 N design load. The factored requirement is **101.027775 N**. The 95,000 N/mm grade is unresolved because this value lies within its capacity bracket, while the lower grades fail. Changing only the factor to 1.00027 verifies the 95,000 grade at 101.02727 N. A factor of 1.00028 exceeds its upper bound at 101.02828 N. The factor's decimal representation multiplies the qualification load exactly. The screen compares that product with the existing conservative bounds before rounding the displayed load up. A demand equal to the upper bound alone remains unresolved. These illustrative factors test the static model near its boundary.

For the unresolved 1.000275 factor, set `--pin-shared-refinements 4`. The solver spends two splits on the 95,000 N/mm grade at 149.95 mm, raising its guaranteed capacity from 101.02738701956508 to **101.02786724331496 N**. This verifies the exact **101.027775 N** demand and leaves two splits unused. With a shared budget of one, or an endpoint cap of one, the overload remains unresolved. The 85,000 and 90,000 grades remain witnessed failures and receive no overload splits. Nominal-load qualification precedes overload refinement.

To choose a support for the overload and then narrow its capacity bracket, use `--pin-right-support-catalog 94000 95000 96000 --pin-overload-factor 1.000275 --pin-capacity-width-n .00001 --pin-shared-refinements 8` in the 0.01 µm margin example. The 94,000 grade passes at 101 N but cannot carry 101.027775 N. It receives no precision splits. For the 95,000 grade, **two splits verify the overload** at the longer span. **Four further splits** meet the requested width for that grade, leaving two shared splits unused. With a total budget of two, the same overload selection is verified and the bracket width remains unresolved. The allocation log records the two purposes separately.

Supplier lists may be entered in any order. In the preceding example, use `--pin-right-support-catalog 96000 94000 95000 --pin-shared-refinements 0`. The replacement for the failed 94,000 N/mm grade is **96,000 N/mm**, the next stiffer offered grade verified at 101.027775 N. The intervening 95,000 grade remains unresolved. With eight shared splits, **95,000 N/mm** becomes the verified replacement. For each failed grade, `overload_selection.replacements_for_failed_grades` reports the next verified option and the nearest intervening unresolved option. A null verified replacement means the supplied catalog has no verified stiffer option at the current analysis budget.

At zero shared splits, selecting 96,000 N/mm adds **2,000 N/mm of nominal right-support stiffness** over the failed grade and **1,000 N/mm** over the unresolved 95,000 grade. With eight splits, selecting 95,000 N/mm requires only **1,000 N/mm** above the failed grade. The report records these differences in `verified_minus_failed_nominal_n_mm` and `verified_minus_nearest_unresolved_nominal_n_mm`. Each difference is null when either grade in that comparison is absent.

For that same zero-split replacement, `centered_load_deflection_comparison` applies **101.027775 N** at the center of the **149.95 mm** installed span for each grade. The model uses the minimum pin diameter and both supports' guaranteed stiffnesses. Peak displacement relative to the fixed datum falls from **20.102638 µm** for the failed 94,000 grade to **20.096744 µm** for the verified 96,000 grade, a reduction of **0.005894 µm**. The corresponding peaks lie 74.99669 and 74.98916 mm from the left support. The unresolved 95,000 grade gives 20.099660 µm in this centered case. These predictions scale the elastic beam and spring settlements linearly with force. Qualification over off-center loads still uses the separate load-position search.

In the same zero-split example, `failed_grade_witness_comparison` reapplies **101.027775 N** at the position that sets the failed grade's capacity upper bound. At the 149.95 mm span, the load acts **0.0341797 mm right of center**. Peak displacement is **20.102643 µm** with the 94,000 N/mm support, **20.099663 µm** with 95,000 N/mm and **20.096745 µm** with 96,000 N/mm. Against the adjusted 20.09971 µm limit, the middle grade passes at this particular position. Its full load-position range remains unresolved. Each row identifies the load coordinate and the separate location of peak displacement. The range-capacity bounds retain the global qualification verdict.

At that witnessed load position, `local_displacement_margin_um` subtracts the predicted peak from the adjusted 20.099710 µm limit. The 94,000, 95,000 and 96,000 N/mm grades have signed margins of **−0.002933**, **+0.000047** and **+0.002965 µm**, respectively. The adjacent `full_range_overload_status` values are `failed`, `unresolved` and `verified`. The displayed margins use the computed peak to floating-point precision. The local pass flag uses the beam solver's limit comparison.

The same witness includes `local_bending_stress_margin_mpa`, the allowable bending stress minus the predicted peak bending stress. To reproduce a stress-controlled failure, use `--pin-bending-limits 14.47 25 --pin-right-support-catalog 94000 96000 --pin-overload-factor 1.000275` in the preceding example. At the 149.95 mm span, the centered 101.027775 N load produces **14.470175 MPa**, a margin of **−0.000175 MPa** for both supports. Vertical spring stiffness changes settlement, while static equilibrium sets the bending moment in this simply supported pin. Both supports pass the local displacement check and fail the stress check. Each failed grade retains its witness and the verified replacement field is null.

For the 94,000 N/mm support in the 14.47 MPa example, the smallest passing nominal pin diameter is **13.876055916407132 mm**, with a 0.01 mm diameter shortfall. At the limiting load position the revised pin develops **14.47 MPa** and deflects **20.102322 µm**. On a 0.001 mm drawing grid, round the diameter up to **13.877 mm**. The underlying calculation uses the solid pin section modulus at minimum material. `local_stress_diameter_sizing.replay` checks stress and displacement at that site. A changed drawing requires a new mating-clearance and full load-range check.

With the original 20.10971 µm displacement limit, set `--pin-bending-limits 14.47 20.10971 --pin-right-support-catalog 94000 96000` in the 0.01 µm reserve example. The 96,000 N/mm support gives a stress-controlled repair. Its **13.877 mm** drawing pin verifies the 101.027775 N overload across the ±10 mm load-position range at both **149.85 and 149.95 mm** spans. At the 90.65 and 93.35 mm pivot limits, the mating pin falls short of the requested clearance including reserve by **0.316 and 0.170 µm**, respectively. The larger pin therefore fails the combined check. `local_stress_diameter_sizing.shop_grid_replay` uses minimum pin material for the structural replay and maximum material for the pin clearance. It retains the existing housing design. The initial range subdivision can return unresolved for a design near its structural limit.

The 13.877 mm pin can retain the specified clearance reserve by tightening its symmetric diameter tolerance. At the limiting pivot, reducing the allowable oversize by Δd increases the radial margin by Δd/(2 cos θ), where θ is the pin tilt. The maximum tolerance is about **±0.00936845 mm**. On the existing 0.001 mm drawing grid, **13.877 ±0.009 mm** leaves **0.184 and 0.330 µm** of radial margin at the two pivot endpoints. The higher minimum material diameter also passes the structural replay across the specified load positions and both installed spans. The `symmetric_pin_tolerance_repair` result assumes the original shaft, support and alignment conditions. The narrower production tolerance requires separate manufacturing capability evidence.

The catalog field `repaired_pin_comparisons` evaluates each distinct tightened drawing across all offered right supports. In the preceding example, **both 94,000 and 96,000 N/mm** verify the **13.877 ±0.009 mm** drawing under the 101.027775 N overload at both installed spans across the ±10 mm load range. The lowest verified offered stiffness is therefore **94,000 N/mm**. The two pivot clearance margins are common to both supports. The comparison retains the previously calculated structural results for the grade that produced the repair.

For the same 13.877 ±0.009 mm drawing, the 94,000 N/mm support guarantees **0.041345 N** of additional static load beyond 101.027775 N. The 96,000 N/mm support guarantees **0.042499 N** (both values rounded down). The 149.95 mm span governs each guarantee. Each candidate lists the conservative supported load, a separate upper bound on capacity, and the signed difference between the supported load and the required overload. The report reuses the two span searches for each grade. These load margins apply to the pin's stress and displacement under the specified static load-position range.

To compare maximum static loads for the verified grades, inspect `repaired_pin_comparisons[].capacity_order`. With the 13.877 ±0.009 mm pin, the 94,000 N/mm grade has a capacity upper bound of **101.069737 N**, below the 96,000 grade's guaranteed **101.070274 N** (outward rounding). The 96,000 grade therefore supports a strictly higher maximum load, although 94,000 remains the lowest offered grade verified for the requested overload. If several upper bounds reach or exceed the largest guaranteed load, the report lists those grades as possible leaders. Touching bounds also leave the ranking open.

Append `--pin-min-capacity-gain-n .0005` to ask whether moving from the lowest verified stiffness to another verified grade gains at least 0.0005 N of static capacity on the same drawing. For 94,000 to 96,000 N/mm, the certified gain lies between **0.0005384 and 0.0011537 N** (rounded outward). The request passes. A 0.001 N target remains unresolved, while a 0.002 N target exceeds the upper gain bound. The gain interval subtracts the reference upper capacity from the alternative lower capacity for its lower endpoint, and uses the opposite endpoints for its upper endpoint.

For the unresolved 0.001 N upgrade target, append `--pin-min-capacity-gain-n .001 --pin-gain-refinements 8`. Eight bisections per installed span for the 94,000 grade tighten the gain interval to **0.0005384 to 0.0005401 N**. The 96,000 grade still carries more load, but the improvement falls short of 0.001 N. One split per span leaves the target unresolved. The report retains the initial comparison and counts actual splits per grade and span. This optional budget applies only to repaired-drawing gain comparisons.
