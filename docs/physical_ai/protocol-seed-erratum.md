# Seed metadata in the length-transfer reports

The [factorial report](design-support-factorial.md) contains both starts in
`seeds_rad`. Its inherited `protocol.seed_q_rad` describes the original
start only. The [length-transfer report](short-length-transfer.md) records the
new start in its top-level `seed_q_rad`, while its inherited
`protocol.seed_q_rad` still describes the original start. The
[schedule](short-length-schedule.md) and [calibration](short-length-calibration.md)
reports inherited that same protocol block.

For the length, schedule and calibration experiments the authoritative start is
the new seed (0.02, −0.48, 0.98, 0, −0.50, 0.01) rad. The source requests,
initial joint states and reference endpoints identify the actual trials. The
schedule and calibration replays read the start from the length-transfer
report's top-level field. The nested original seed is stale metadata. It does
not identify the executed start for those reports.

The original report bytes and their hashes remain unchanged so their
descendants can be reproduced. When consuming these reports, use the
authoritative top-level seed or validate the initial trace state against the
new-start source. Do not infer a length experiment's seed from its inherited
protocol block. This correction does not change the reported numerical
outcomes.
