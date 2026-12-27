# Forearm length tolerance at 120 g

The [120 g nominal trial](ak70-short-link-120g.md) left 0.036240 N·m of
encoder torque margin. This study perturbs the selected forearm by −1 and
+1 mm, keeping its section, AK70 drive, payload, world goals, policy and
acceptance gates fixed. Each sample updates mass, inertia and wrist origin,
retargets the commissioning datum, and establishes its own release before
the two task runs. No failed gate is replaced by a nominal state.

| Length | Encoder peak | Drain peak | Encoder final error |
| --- | ---: | ---: | ---: |
| 124.462 mm | 3.657134 N·m | 3.245583 N·m | 0.216 mm |
| 125.462 mm | 3.663760 N·m | 3.254152 N·m | 0.232 mm |
| 126.462 mm | 3.670398 N·m | 3.262745 N·m | 0.246 mm |

Both perturbed designs passed commissioning and all nine task gates. The
longest sample leaves 0.029602 N·m against the 3.700 N·m encoder cap.
The three lengths are discrete simulated samples. They do not establish a
continuous tolerance interval, manufacturing yield, thermal rating or
hardware performance.

The [evidence](embodiment-ak70-length-tolerance-v1.json) retains commissioning
and task traces, design hashes, policy provenance and the nominal comparison.
Run once with a time bound and compare the result

```sh
timeout 480 .venv/bin/python -m projects.manipulator.embodiment_ak70_length_tolerance > /tmp/length-tolerance.json
cmp /tmp/length-tolerance.json docs/physical_ai/embodiment-ak70-length-tolerance-v1.json
```

The next experiment should test a manufacturing variable jointly with length
under a registered task and load, retaining any failures and the separate
commissioning evidence.
