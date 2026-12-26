"""Review private GPU snapshots against an explicitly identified process lifetime."""
import argparse
import json
from pathlib import Path

from scripts.summarize_app_gpu_samples import number, summarize


def review(record):
    if record.get("schema") != "daedalus.app_process_snapshots.v1":
        raise ValueError("Unsupported snapshot schema")
    target = record["target"]
    if type(target.get("pid")) is not int or target["pid"] <= 0 or not isinstance(target.get("start_token"), str) or not target["start_token"]:
        raise ValueError("A PID and process lifetime token are required")
    identity = target["pid"], target["start_token"]
    samples, active_rows = [], []
    start, end = number(record["run_start_s"]), number(record["run_end_s"])
    for row in record["samples"]:
        t, device = number(row["t_s"]), number(row["device_used_mib"])
        if type(row.get("complete")) is not bool or not isinstance(row.get("processes"), list):
            raise ValueError("Explicit snapshot completeness and process list required")
        seen, value = set(), None
        for proc in row["processes"]:
            pid, token = proc.get("pid"), proc.get("start_token")
            if type(pid) is not int or pid <= 0 or pid in seen or not isinstance(token, str) or not token:
                raise ValueError("Invalid or duplicate process identity")
            seen.add(pid)
            memory = number(proc["used_mib"]) if proc.get("used_mib") is not None else None
            if (pid, token) == identity:
                value = memory
        # An absent process is zero only in a complete snapshot.
        if identity[0] not in seen or all(p.get("start_token") != identity[1] for p in row["processes"] if p["pid"] == identity[0]):
            value = 0. if row["complete"] else None
        samples.append(dict(t_s=t, device_used_mib=device))
        if start <= t < end:
            active_rows.append((device, value))
    base = summarize({**record, "schema":"daedalus.app_gpu_samples.v1", "samples":samples})
    known = [v for _, v in active_rows if v is not None]
    return dict(schema="daedalus.app_process_review.v1", run_id=base["run_id"],
                source_sha256=base["source_sha256"], device_summary=base,
                known_target_samples=len(known), unknown_target_samples=len(active_rows)-len(known),
                observed_target_peak_mib=max(known) if known else None,
                target_exceeds_device_samples=sum(v is not None and v > d for d,v in active_rows),
                scope="Identity-matched sampled memory only. A lifetime token must come from "
                      "independent process evidence. Missing or incomplete snapshots cannot establish "
                      "a true peak or verify the application identity.")


def synthetic_audit():
    rows = []
    for memory in (384, 64):
        record = dict(schema="daedalus.app_process_snapshots.v1", run_id="synthetic",
                      device_id="synthetic", source_sha256="0"*64,
                      target=dict(pid=42, start_token="first"), run_start_s=1., run_end_s=2.,
                      expected_interval_s=.25, samples=[
                          dict(t_s=0., device_used_mib=128, complete=True, processes=[]),
                          dict(t_s=1., device_used_mib=512, complete=True, processes=[
                              dict(pid=42, start_token="first", used_mib=memory),
                              dict(pid=7, start_token="other", used_mib=512-memory)]),
                          dict(t_s=1.25, device_used_mib=512, complete=True, processes=[
                              dict(pid=42, start_token="reused", used_mib=400)]),
                          dict(t_s=1.5, device_used_mib=512, complete=False, processes=[]),
                          dict(t_s=2., device_used_mib=128, complete=True, processes=[])])
        result = review(record)
        rows.append(dict(device_peak_mib=result["device_summary"]["observed_device_peak_mib"],
                         target_peak_mib=result["observed_target_peak_mib"],
                         known_samples=result["known_target_samples"],
                         unknown_samples=result["unknown_target_samples"]))
    return dict(schema="daedalus.app_process_identity_control.v1", rows=rows,
                scope="Synthetic snapshots with identical device peaks, different target memory, "
                      "a reused PID and an incomplete snapshot. No GPU or APP was measured.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, nargs="?", help="Private snapshot record; omit for synthetic control")
    args = p.parse_args()
    result = review(json.loads(args.record.read_text())) if args.record else synthetic_audit()
    print(json.dumps(result, indent=2, allow_nan=False))
