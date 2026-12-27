"""Compare matched indicator returns and withhold decisions beyond measured horizons."""
from . import embodiment_indicator_plunger_coverage as io

PINS=(
    ("embodiment-indicator-return-attribution-v1.json","598f362afd21293b4060cc5e84a39569565fb891ded1b0656c5c3a3ba837f9f6"),
    ("embodiment-heavy-return-transfer-v1.json","260d10753b37f3a2b61ce7b4850148b7fe909c3597d794376b71ccc4393ad782"),
    ("embodiment-heavy-relay-successor-v1.json","2db459279a3fb808578e6a75b8e406a2cdd498082c6fa779f712c7323572b913"),
    ("embodiment-heavy-second-return-retime-v1.json","78c135044fb496fcffc12c6e7a4150d4ca105cab3531b0002f9d94c07ae0e513"),
    ("embodiment-independent-reset-pair-v1.json","f6c1f915fb7add178ed569c113a840ce17c10c004f16b7777969528138134406"))
digest=io.choice.digest
STATE=("q_rad","qd_rad_s","reference_q_rad")


def trace(run):
    if run["trace_sha256"]!=digest(run["trace"]):
        raise ValueError("Modified trace")
    return run["trace_sha256"]


def endpoint(run,i):
    return {k:run["trace"][i][k] for k in STATE}


def frontier(metrics):
    def dominates(x,y):
        return all(x[k]<=v for k,v in y.items()) and any(x[k]<v for k,v in y.items())
    return sorted(k for k,r in metrics.items() if not any(dominates(v,r) for v in metrics.values()))


def audit(root=io.choice.ROOT):
    light,heavy,relay,conditional,reset=[io.read(root,r) for r in PINS]
    p=light["protocol"]
    conditions=("ticks","rates_hz","payload_kg","caps","limits","peak_cap_nm","rms_cap_nm")
    if any(p[k]!=heavy["protocol"][k] for k in conditions) or p["ticks"]!=48:
        raise ValueError("Unmatched first-return clocks or limits")
    rows={}
    metrics={}
    for d,src in zip(reset["rows"],(light,heavy),strict=True):
        key=str(d["wall_mm"])
        protocol,run,a=src["protocol"],src["run"],src["assessment"]
        start=d["result"]["run"]
        if (d["identity"]!=protocol["identity"] or trace(start)!=protocol["start_trace"] or
                endpoint(start,-1)!=endpoint(run,0) or protocol["target"]!=d["release"] or
                endpoint(run,-1)!=a["final"] or digest(protocol)!=src["protocol_sha256"]):
            raise ValueError("Unmatched arm or achieved state")
        h=trace(run)
        metrics[key]=dict(mass_kg=d["identity"]["mass_kg"],stress_pa=run["stress_pa"],
                          shoulder_rms_nm=a["shoulder_rms_nm"],tracking_m=run["trace"][-1]["error_m"])
        rows[key]=dict(arm_sha256=d["identity"]["arm_sha256"],first_return_trace=h,source_indicator_trace=trace(start),
                       first_return_failed_gates=a["failed"],exact_archived_successor=a["exact_next_start"],
                       stress_margin_pa=p["caps"]["stress_pa"]-run["stress_pa"],
                       prefix_margin_nm=p["rms_cap_nm"]-src["actual_prefix_rms_nm"],
                       first_return_eligible=all(a["checks"].values()) and src["actual_prefix_rms_nm"]<=p["rms_cap_nm"],
                       measured_following_relay=None,conditional_second_return=None,
                       full_batch_rms_nm=None,full_batch_status="incomplete")
    rr=relay["result"]["run"]
    cr=conditional["run"]
    if (relay["registration"]["body"]["parent_trace_sha256"]!=rows["3.66"]["first_return_trace"] or
            conditional["protocol"]["start_trace"]!=trace(rr) or endpoint(heavy["run"],-1)!=endpoint(rr,0) or
            endpoint(rr,-1)!=endpoint(cr,0) or conditional["operational_status"]!="withheld_prefix_rms"):
        raise ValueError("Broken or operationally mismatched suffix")
    rows["3.66"].update(measured_following_relay=dict(trace_sha256=trace(rr),physical_pass=relay["result"]["assessment"]["passed"],
                          prefix_rms_nm=relay["duty"]["prefix_shoulder_rms_nm"],within_prefix_budget=relay["duty"]["within_prefix_budget"]),
                        conditional_second_return=dict(trace_sha256=trace(cr),physical_pass=not conditional["assessment"]["failed"],
                          prefix_rms_nm=conditional["conditional_duty"]["prefix_rms_nm"],operational_credit=False))
    eligible={k:metrics[k] for k,r in rows.items() if r["first_return_eligible"]}
    return dict(schema="daedalus.return_horizon_choice.v1",sources=dict(PINS),controls={k:p[k] for k in conditions},
                measured_first_return_metrics=metrics,rows=rows,raw_tradeoff_frontier=frontier(metrics),
                qualified_frontier=frontier(eligible),first_return_selection=min(eligible,key=lambda k:(metrics[k]["mass_kg"],k)) if eligible else None,
                full_batch_selection=None,full_batch_reason="No completed four-visit trace; first-return stress disqualifies the lighter path, "
                "and the heavier path already exceeds the observed prefix RMS limit. Final RMS is unmeasured for both.",
                scope="Two independently commissioned designs, matched task and first-return timing, design-specific states. "
                "Later evidence exists only on the heavier arm; conditional motion does not extend operational coverage.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
