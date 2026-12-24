# Can the frozen position clone start the completed shelf route?

The entry audit uses the registered synthetic shelf goals in their original order and the actual initial short-arm joint state from the authored wrist-fold trial. Forward kinematics on the hash-verified arm supplies the TCP observation. The clone accepts two XYZ positions in base-frame metres and predicts a displacement. Its versioned gate checks the requested displacement against the convex hull of the frozen checkpoint’s training inputs. The training families are terrace and dogleg. The reused shelf family keeps its registered held-out split.

At the first request the observed TCP was (530.418, 169.191, −10.610) mm and the goal was (480, 170, −40) mm. The maximum signed distance to a training-hull facet plane was +51.808 mm, above the gate’s 1 picometre numerical tolerance. The gate abstained before inference. The remaining two sites have no policy requests, commands or error scores. The authored IK/fold reference reached all three checkpoints with 0.824, 0.652 and 0.596 mm errors at 3, 7.5 and 12 s. Those scores belong exclusively to the reference. This entry audit provides no policy rollout, actuator or hardware result.

Regenerate the compact artifact and check the no-inference guard, signed facet distance and reference hashes:

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_entry > /tmp/shelf-clone-entry.json
cmp /tmp/shelf-clone-entry.json docs/physical_ai/embodiment-shelf-clone-entry-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_entry.py
```
