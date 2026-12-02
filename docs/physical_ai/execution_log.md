# Beta execution ledger

## Current checkpoint — 2026-12-02

Durable checkout: `/Users/ruellelabs/Desktop/git/daedalus-engineering-ai`.
Use this checkout, not the historical `/tmp/daedalus-roadmap-20261202` copy.
Local artifacts: `artifacts/beta/`; ignored by Git. Never store credentials,
verification codes, personal inbox content or private host addresses in this log.

The user requested recurring work every ten minutes. The Codex heartbeat
`daedalus-aeropyle-beta-research` is active. Each invocation should inspect this
ledger and current work before starting a bounded, non-overlapping unit.

## Implemented and executed

- Added `scripts/prepare_beta_asset.py`: single-solid STL to GLB, explicit m/mm
  units and y/z up axis, source preservation, hashes, environment versions,
  transform matrix and output bounds/volume. Rejects invalid topology and
  existing output directories; preserves failed run diagnostics.
- Added `requirements-beta.txt` for lightweight preparation without the CUDA
  stack. Installed in this checkout's `.venv` (Python 3.12, macOS arm64).
- `env -u PYTHONPATH .venv/bin/python -m pytest tests/test_beta_asset.py -q`:
  **4 passed**. Tests cover analytic volume and asymmetric transformed bounds,
  metre-scale input, open-mesh refusal and overwrite prevention.
- Generated an analytic box control in
  `artifacts/beta/preflight_20261202/bundle/`: 12 triangles, approximately
  0.000024 m³. Input STL: 684 bytes; output GLB: 1,528 bytes. This is format
  conversion, not compression. No optimization benefit is claimed.

These checks do not complete PAI-0 or PAI-1. The 13-family CAD regeneration,
STEP reference linkage, collision contract, functional annotations and textures
remain outstanding. The full solver suite was not run on this macOS host.

## Registration and access

- Luma approval was observed in the user's browser mail account.
- GRENETA signup completed by the user and authenticated navigation was verified.
  The verification message was in spam. Do not repeat signup or request codes.
- The authenticated APP download page currently says the installer is coming
  soon. No installer command is available. It lists one PC per account and a
  root-installed license runtime; choose the Ubuntu target before activation.
- The connected Gmail integration did not show the user's relevant messages;
  the open browser mailbox did. Do not assume the connector is this mailbox.
- The user wants SSH setup assistance. No Ubuntu host is configured in this
  Mac's SSH configuration. Await Ubuntu username, address and whether it shares
  the Mac's network. Do not request passwords or private keys in chat.
- Accessible local host: Darwin arm64. It cannot validate the Ubuntu/NVIDIA APP.
  No remote GPU connection or APP installation has been performed.

## Guide-derived constraints

[Tester guide](https://app.notion.com/p/AeroPyle-Beta-Tester-Guide-42adb5e2c21a811a94a1f04bb60f2979)
and [APP guide](https://app.notion.com/p/Getting-started-with-AeroPyle-English-42adb5e2c21a814eb812d312ebe06951)
were read on 2026-12-02.

- APP first-input workflow uses GLB; Ubuntu 24.04 x86_64 and NVIDIA SM 80, 86,
  89 or 120 are listed. Installer includes CUDA 12.8 runtime. Confirm all driver,
  VRAM and installed-build requirements on the actual target.
- Use the official account-specific download instructions only after access.
- Nonduplicate authorized workflow cases and reproducible evidence matter more
  than upload counts. Do not automate uploads without organizer permission.
- Optimizer logs are automatic; issue reports/screenshots are manual. Original
  meshes/textures for reproduction are optional.
- Email says access on Dec 6 and testing from Dec 7. The guide contains conflicting
  dates. A later Luma update observed in the inbox lists Dec 8, 2026 00:00 through
  Feb 7, 2027 23:59 GMT+9. Preserve the timezone discrepancy and verify the actual
  access window; do not silently rewrite all schedules as settled.

## Next units

1. Registration is complete. Check actual beta access when the announced window
   arrives; do not repeatedly poll the unavailable installer every ten minutes.
2. Establish SSH to the user-designated Ubuntu host; verify host identity before
   accepting an unfamiliar host key. Inspect OS, GPU, driver, disk and repository
   state with read-only commands. Do not overwrite a remote checkout.
3. Add CAD/STEP-to-mesh lineage and regenerate one sample per family with explicit
   persistent STEP paths. Preserve refusals. Install only needed dependencies.
4. Add a batch manifest and result-ingestion schema with original/variant identity,
   job IDs, timings, byte counts, topology/feature checks and failure reasons.
5. Before beta access, run local controls. After verified access, run one supported
   GLB workflow, collect the result, then expand to distinct functional cases.

## Scheduled preparation checkpoint — 2026-12-02, 18:02 KST

- Added `scripts/collect_beta_result.py` for manually obtained GLB results. It
  verifies source hashes, records operator-declared job/tool/version, preserves
  result bytes and source manifest, and computes size/count/bounds statistics.
  It does not infer fidelity, task success, runtime gains or actual beta execution.
- Combined preparation/collection tests: **7 passed in 0.19 s** on macOS arm64.
  Additional controls reject a changed source and preserve an existing report.
- Executed `local_null_001` in
  `artifacts/beta/preflight_20261202/null_result/`: identical 1,528-byte inputs,
  12 triangles each, zero byte reduction. This was a local identity control,
  not an AeroPyle run.
- Registration is complete; corrected the scheduler's stale password-handoff
  instruction. SSH details remain pending; no repeated request was sent.
- Next independent task: connect preserved CAD/STEP sources to the existing
  lightweight pipeline, with explicit tessellation settings and family identity.

## CAD preparation checkpoint — 2026-12-02

- Installed the repository's optional CAD dependency in the local venv:
  build123d 0.13.0 with cadquery-ocp-novtk 8.0.1.1.0.
- Added `scripts/prepare_beta_cad.py`, reusing the existing hollow-section CAD
  exporter. Preserves parameters, STEP, tessellated STL, GLB, file hashes and
  linear/angular tessellation settings. Reimports STEP before tessellation and
  checks analytic, STEP and GLB volumes. It covers one family only.
- Targeted suite: **12 passed in 3.01 s** after restart. The added independent
  slab-decomposition reference checks a hollow section; invalid wall dimensions
  are refused before output creation. No solver or robot-task suite was run.
- Artifact `artifacts/beta/hollow_20261202_001/`: dimensions 0.1 × 0.02 × 0.03 m,
  wall 0.002 m; analytic and STEP volume 0.0000184 m³. GLB volume relative error
  2.849037284979872e-7. No AeroPyle optimization or physical test was performed.
- SSH installation instructions were supplied. The user provided a target
  account/address in chat and moved the Mac onto the same local network.
  The target SSH port is now reachable. First-use server fingerprint comparison
  is awaiting user confirmation; no host trust or authentication was changed.
- Next: complete verified SSH authentication and inspect the target read-only.
  Extend CAD sampling beyond this one-family pilot without claiming that the
  thirteen-family engine has been reproduced.

## Ubuntu inventory — 2026-12-02

Dedicated-key SSH login succeeded after out-of-band host-key verification.
The target runs Ubuntu 24.04.5 LTS x86_64, Python 3.12.3, 24 available CPU
threads and 30 GiB usable RAM. Its workspace filesystem has 875 GiB free.
The NVIDIA display device (PCI 10de:2d59) is bound to nouveau. nvidia-smi is
unavailable and GPU model/VRAM remain unverified. The desktop guide lists
64 GB minimum RAM and 1 TB workspace. Prioritize WEB beta and CPU geometry
preparation while desktop hardware eligibility is unresolved. Next: reproduce
the existing geometry controls in an isolated Ubuntu workspace.

## Desktop pilot on the 32 GB machine

The operator accepts slower execution and requests a desktop trial on this
machine. Keep APP in scope alongside WEB. A 1,576-byte synthetic hollow-section
GLB was streamed to Ubuntu. Python parsed the GLB header and JSON, found one
mesh, and reproduced the local SHA-256. This establishes input integrity only.

Before the APP trial, identify actual VRAM and a compatible NVIDIA driver.
When the official installer is available, record whether it enforces the memory
minimum. If installation and startup succeed, run one texture-free mesh and
one job at a time. Record peak host memory, swap, GPU memory, elapsed time,
exit status and output integrity. Increase input size only after the previous
job completes. Preserve any refusal or out-of-memory diagnostic. An 8 GiB
swap partition is available; assess actual pressure before considering changes.
