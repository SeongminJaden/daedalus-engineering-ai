"""Applied joint work and RMS torque from held actuator commands and achieved motion."""
import math
from . import embodiment_station_design_cover as cover

digest=cover.io.choice.digest


def six(values):
    if not isinstance(values,(list,tuple)) or len(values)!=6 or any(
            type(v) not in (int,float) or not math.isfinite(v) for v in values):
        raise ValueError("Expected six finite joint coordinates or torques")
    return values


def summarize(run):
    rows=run["trace"]
    if digest(rows)!=run["trace_sha256"]:
        raise ValueError("Trace digest mismatch")
    if (run["stop"] is not None or not run["checks"]["completed"]):
        return dict(status="incomplete",trace_sha256=run["trace_sha256"],metrics=None)
    if len(rows)!=run["ticks"]+1 or len(rows)<2 or rows[-1]["command"] is not None:
        raise ValueError("Incomplete interval endpoints or fictitious terminal command")
    work=[[] for _ in range(6)]
    squared=[[] for _ in range(6)]
    durations=[]
    for tick,(a,b) in enumerate(zip(rows,rows[1:])):
        dt=b["time_s"]-a["time_s"]
        if a["tick"]!=tick or b["tick"]!=tick+1 or not math.isfinite(dt) or dt<=0 or a["command"] is None:
            raise ValueError("Invalid held-command interval")
        durations.append(dt)
        for i,(q0,q1,tau) in enumerate(zip(six(a["q_rad"]),six(b["q_rad"]),six(a["command"]["applied_nm"]),strict=True)):
            work[i].append(tau*(q1-q0))
            squared[i].append(dt*tau*tau)
    duration=math.fsum(durations)
    axes=[dict(axis=i+1,net_j=math.fsum(w),positive_interval_j=math.fsum(max(0.,x) for x in w),
               absorbed_interval_j=math.fsum(max(0.,-x) for x in w),rms_applied_nm=math.sqrt(math.fsum(s)/duration))
          for i,(w,s) in enumerate(zip(work,squared))]
    metrics={k:math.fsum(a[k] for a in axes) for k in ("net_j","positive_interval_j","absorbed_interval_j")}
    return dict(status="observed",trace_sha256=run["trace_sha256"],intervals=run["ticks"],
                metrics=dict(metrics,duration_s=duration,axes=axes))


def audit(root=cover.io.choice.ROOT):
    records=cover.inventory(root)
    reset,relay=[cover.io.read(root,ref) for ref in (cover.RESET,cover.RELAY)]
    unique={}
    rows=[]
    def store(run):
        h=run["trace_sha256"]
        if h not in unique:
            unique[h]=summarize(run)
        elif digest(run["trace"])!=h:
            raise ValueError("Inconsistent shared trace")
        return h
    for a,b in zip(reset["rows"],relay["rows"],strict=True):
        wall=str(a["wall_mm"])
        commissioning=[store(a["phases"][n]["run"]) for n in ("movement","hold")]
        for station,run in (("indicator",a["result"]["run"]),("relay",b["run"])):
            witness=records[station][wall]
            if run["trace_sha256"]!=witness["trace_sha256"]:
                raise ValueError("Wrong task trace")
            rows.append(dict(station=station,wall_mm=a["wall_mm"],identity=a["identity"],
                             release_sha256=witness["release_sha256"],commissioning=commissioning,
                             task=store(run),passed=witness["gates"]))
    return dict(schema="daedalus.station_joint_work.v1",sources=dict((cover.RESET,cover.RELAY)),unique_traces=unique,
                rows=rows,scope="Held applied joint torque times achieved angular displacement gives net joint-side mechanical "
                "work. Positive and absorbed values split interval net work; intra-tick reversals may increase both. "
                "RMS is time weighted. Shared commissioning counted once per design. No motor efficiency, thermal or battery model.")


if __name__=="__main__":
    print(cover.io.choice.encoded(audit()),end="")
