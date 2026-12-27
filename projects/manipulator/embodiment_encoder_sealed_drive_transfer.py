"""Freeze encoder-only selections before opening the retrospective drain transfer."""
import json
import math
from . import embodiment_encoder_drain_drive_panel as panel

fmt=panel.fmt
PANEL=("embodiment-encoder-drain-drive-panel-v1.json","4059a1c8eb84bd0db940a9e95d2dbf76e03ea979e44b0e3e1da4d2f1bdb4370d")
DRIVES=("ak70","ak80")
CAPS=(3.70,3.69)


def development(root):
    rows={}
    shared=None
    for drive in DRIVES:
        ref=panel.PINS[drive]
        doc=fmt.read(root,*ref)
        p=doc["plan"]
        protocol={k:p[k] for k in ("goal_m","policy_sha256","caps","limits","rates_hz","payload_kg","clock_ticks","section_mm","reset")}
        if fmt.digest(p)!=doc["plan_sha256"] or (shared is not None and protocol!=shared):
            raise ValueError("Inconsistent encoder protocol")
        shared=protocol
        state=p["reset"]
        for name in ("movement","hold"):
            stage=doc["commissioning"][name]
            if not stage["released"] or stage["failures"]:
                raise ValueError("Unqualified commissioning")
            state=panel.verify_trace(stage["run"],state)
        run=doc["run"]
        if (state!=doc["release"] or set(doc["checks"])!=panel.GATES or doc["status"]!=
                ("passed" if all(doc["checks"].values()) else "failed") or run["trace"][-1]["tick"]!=64):
            raise ValueError("Invalid encoder outcome")
        panel.verify_trace(run,state)
        rows[drive]=dict(task="encoder",drive=p["design"],source=ref,release=fmt.digest(state),checks=doc["checks"],
                         peak_requested_nm=run["peak_requested_nm"],trace_sha256=run["trace_sha256"])
    return dict(protocol=shared,rows=rows)


def seal(dev,cap):
    if set(dev)!={"protocol","rows"} or set(dev["rows"])-set(DRIVES):
        raise ValueError("Unexpected development inputs")
    if not math.isfinite(cap) or not 0<cap<=dev["protocol"]["caps"]["requested_torque_nm"]:
        raise ValueError("Invalid torque budget")
    cases,eligible={},[]
    for drive in DRIVES:
        row=dev["rows"].get(drive)
        if row is None:
            cases[drive]=dict(status="unknown",failed=None)
            continue
        if row["task"]!="encoder" or tuple(row["source"])!=panel.PINS[drive]:
            raise ValueError("Selection accepts encoder evidence only")
        if set(row["checks"])!=panel.GATES or not all(type(v) is bool for v in row["checks"].values()):
            raise ValueError("Missing encoder gates")
        failed={k for k,v in row["checks"].items() if not v}
        if row["peak_requested_nm"]>cap:
            failed.add("torque_budget")
        cases[drive]=dict(status="ineligible" if failed else "eligible",failed=sorted(failed))
        if not failed:
            eligible.append((row["drive"]["mass_kg"],drive))
    body=dict(training_used=False,selection_task="encoder",development_sha256=fmt.digest(dev),torque_cap_nm=cap,
              objective="minimum modeled forearm-plus-drive mass, then drive ID",cases=cases,
              choice=min(eligible)[1] if eligible else None)
    return dict(body=body,sha256=fmt.digest(body))


def score(receipt, drain_rows):
    body=receipt["body"]
    if fmt.digest(body)!=receipt["sha256"]:
        raise ValueError("Changed sealed decision")
    if set(drain_rows)!=set(DRIVES):
        raise ValueError("Incomplete comparator roster")
    results={}
    for drive,row in drain_rows.items():
        if row["task"]!="drain" or row["drive"]!=drive:
            raise ValueError("Unexpected transfer task or drive")
        if row["dynamic_pass"] is None:
            if any(row[k] is not None for k in ("metrics","checks","trace_sha256","source")):
                raise ValueError("Censored transfer has physical labels")
            results[drive]=dict(status="unknown",trace_sha256=None,torque_margin_nm=None)
        else:
            margin=body["torque_cap_nm"]-row["metrics"]["torque_nm"]
            results[drive]=dict(status="passed" if row["dynamic_pass"] and margin>=0 else "failed",
                                trace_sha256=row["trace_sha256"],torque_margin_nm=margin)
    chosen=body["choice"]
    return dict(decision_sha256=receipt["sha256"],choice=chosen,choice_result=results[chosen] if chosen else None,
                status=results[chosen]["status"] if chosen else "abstained_on_encoder",comparators=results)


def report(root=fmt.ROOT):
    dev=development(root)
    receipts=[seal(dev,cap) for cap in CAPS]
    # The first read that contains drain outcomes occurs after every decision has a seal.
    archive=fmt.read(root,*PANEL)
    d=archive["dataset"]
    if fmt.digest(d)!=archive["dataset_sha256"] or d["sources"]!=dict(panel.PINS.values()):
        raise ValueError("Invalid paired archive lineage")
    transfer=fmt.read(root,*panel.PINS["drain"])
    panel.verify_trace(transfer["run"],transfer["start"])
    drain_rows={row["drive"]:row for row in d["rows"] if row["task"]=="drain"}
    if (drain_rows["ak70"]["trace_sha256"]!=transfer["run"]["trace_sha256"] or
            drain_rows["ak70"]["release_sha256"]!=dev["rows"]["ak70"]["release"] or
            fmt.digest(transfer["start"])!=dev["rows"]["ak70"]["release"]):
        raise ValueError("Transfer trace or common release mismatch")
    return dict(schema="daedalus.encoder_sealed_drive_transfer.v1",development=dev,decisions=receipts,
                transfer_sources=dict((PANEL,panel.PINS["drain"])),scores=[score(r,drain_rows) for r in receipts],
                scope="Retrospective task split. Previously evaluated drain fixture shares an AK70 commissioning release "
                      "with encoder. No fresh holdout, new dynamics, training, or transfer-based reselection.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
