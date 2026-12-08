# AeroPyle manual issue record

Use one record for each distinct, reproducible service issue. Keep this manual
record separate from optimizer logs, which the tester guide says are sent
automatically. Do not claim a log was received unless the workspace confirms
it.

## Run identity

- Manual issue ID:
- Local run ID:
- Observed date and time, including time zone:
- Product: WEB / APP
- Visible product build, or `unknown`:
- Service job ID, or `unavailable`:
- Source case ID:
- Input filename and SHA-256:
- Result filename and SHA-256, or `no result returned`:

## Environment

- Operating system and version:
- Browser and version, if WEB:
- CPU, memory and GPU model, if relevant:
- Connection or workspace state relevant to the issue:

## Reproduction

1. Start from:
2. Select or configure:
3. Run:
4. Observe:

## Expected and observed behavior

- Expected result, with units and the local reference used:
- Observed result, with units:
- Reproduction frequency: `n / N` attempts:
- First observed at:
- Workaround, if any:

## Evidence references

- Daedalus result archive, if a file was returned:
- Relevant local evaluator and report:
- Screenshot or screen recording, if needed:
- Automatic optimizer log: `service-managed; not copied into this report`.
- If an authorized log export exists, record its separate path and SHA-256:

## Submission notes

Attach only authorized synthetic assets. Original files are optional for issue
reproduction; do not include confidential, personal or third-party-restricted
data. Remove account details, session identifiers and other secrets from
screenshots. Describe geometric or task measurements as local calculations
unless they were measured in a simulator or on physical hardware. A synthetic
case is not evidence of real-world robot performance.
