# Exposure rate selection under pixel budgets

The [rate selector](../../scripts/select_workcell_exposure_rate.py) chooses
the lowest registered frame rate whose complete sample set meets both
centroid and RMS spread error caps. Missing measurements prevent a choice.

For the frozen synthetic control, a 20 px centroid cap and 0.25 px spread
error cap select 60 fps. At a 0.5 px centroid cap neither rate qualifies.
The maximum centroid error is 18.486 px at both rates. Maximum spread
error falls from 0.356 px at 30 fps to 0.178 px at 60 fps.

These are projected source-center measurements with a modeled half-frame
exposure. They do not establish camera hardware performance or a WEB result.

```sh
.venv/bin/python -m scripts.select_workcell_exposure_rate COMPARISON.json --centroid-cap-px 20 --spread-error-cap-px 0.25
```
