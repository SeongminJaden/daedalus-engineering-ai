# Hypothetical workcell memory scenarios

The [scenario screen](../../scripts/screen_app_workcell_memory_scenario.py)
uses the pinned local workcell payload estimates. It adds caller-specified
fixed and per-triangle overhead, then subtracts a reserve from the supplied
capacity. It reports the largest per-triangle overhead that fits each source.

An illustrative 512 MiB capacity, 128 MiB reserve, 256 MiB fixed overhead
and 512 bytes per triangle leaves 47,236,992 bytes of modeled margin for
workcell 001. Workcell 002 exceeds the model by 124,752,000 bytes. Their
maximum modeled overheads are 794 and 262 whole bytes per triangle,
respectively. These assumptions are illustrative and do not describe a
verified GPU or AeroPyle allocation.

```sh
.venv/bin/python -m scripts.screen_app_workcell_memory_scenario --capacity-bytes 536870912 --reserved-bytes 134217728 --fixed-bytes 268435456 --bytes-per-triangle 512
```

Actual desktop peak VRAM, device eligibility, billing and runtime remain
unverified. No APP run or cloud resource was used.
