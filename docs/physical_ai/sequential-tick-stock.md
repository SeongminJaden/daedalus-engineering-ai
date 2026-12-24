# Stock interference between clear lateral-approach endpoints

On the taller-base short arm, the base column and forearm intersected at **eight saved controller ticks**, 8 through 15 (0.25000 through 0.46875 s). The largest measured common volume was **1,387.03415 mm³** at tick 10 (0.31250 s). The geometry at those states contradicts a route-level clearance inference from the positive endpoint gaps. The task replay used rigid dynamics without contact response.

The [evidence](embodiment-sequential-tick-stock-v1.json) measures ten nonadjacent hollow-stock pairs at each of 41 achieved states on the [saved 32 Hz replay](sequential-base-dynamics.md). Of 410 measurements, 402 had positive gap and eight had positive common volume. All 30 [previous measurements](sequential-achieved-stock.md) at ticks 0, 20 and 40 reproduced exactly; their minimum gaps were 11.84631, 0.79495 and 0.09700 mm. Tick 20 is the shared waypoint; its single geometry measurement links both source trace entries, whose joint position and velocity agree exactly.

Each row identifies the assembly and achieved joint state by digest, stores its route clock and preserves the source trace-row digest. The study measures saved controller ticks only. It does not locate contact onset or release, evaluate every plant integration step, or certify swept clearance. Adjacent stocks, joint hardware, fixtures and fabrication effects are outside this screen.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_tick_stock > /tmp/short-lateral-stock.json
cmp /tmp/short-lateral-stock.json docs/physical_ai/embodiment-sequential-tick-stock-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_tick_stock.py
```
