"""Seal approach-only minimum-mass choices before scoring a separate fixture."""
from . import embodiment_micrometer_chain_choice as chain

io, digest = chain.io, chain.digest
SOURCES = (chain.prior.SOURCES["lattice"], chain.ADAPTED, *chain.prior.RELEASES.values())
TASKS = ("lattice","high")


def select(root=io.choice.ROOT):
    lattice,adapt,*releases = [io.read(root,r) for r in SOURCES]
    model = adapt["model"]["sha256"]
    parent = adapt["model"]["body"]["parent_sha256"]
    p = lattice["registration"]["body"]
    if (digest(p) != lattice["registration"]["sha256"] or digest(adapt["model"]["body"]) != model
            or digest(adapt["protocol"]) != adapt["protocol_sha256"] or p["combined_model_sha256"] != parent
            or adapt["protocol"]["model_sha256"] != model):
        raise ValueError("Different approach models or protocol")
    designs = {}
    handoffs = {}
    for wall,release in zip(chain.prior.RELEASES,releases,strict=True):
        identity = release["identity"]
        start = dict(identity=identity,release_sha256=digest(release["release"]))
        first, = (r for r in lattice["rows"] if r["start"] == start)
        source = first["executions"][first["policies"]["combined"]["execution"]]
        first_cell,state = chain.inspect_motion(source,start,p["selected_goal_m"])
        next_start = dict(identity=identity,release_sha256=digest(state))
        second, = (r for r in adapt["route"] if r["start"] == next_start)
        reg = second["registration"]
        if (not first_cell["passed"] or first_cell["trace"] != second["predecessor_trace_sha256"]
                or reg["model_sha256"] != model or any(reg[k] != p[k] for k in ("payload_kg","ticks","rates_hz","limits","caps"))):
            raise ValueError("Disconnected approach evidence")
        second_cell,state = chain.inspect_motion(second["adapted"],next_start,adapt["protocol"]["route_goal_m"])
        designs[wall] = dict(identity=identity,policies={model:dict(lattice=first_cell,high=second_cell)})
        handoffs[wall] = dict(trace=second_cell["trace"],start=dict(identity=identity,release_sha256=digest(state))) if second_cell["passed"] else None
    decisions = {k:chain.prior.choose(dict(designs=designs),model,caps,TASKS) for k,caps in chain.CONTEXTS.items()}
    body = dict(sources=dict(SOURCES),model=model,parent=parent,handoffs=handoffs,decisions=decisions,
                protocol={k:p[k] for k in ("payload_kg","ticks","rates_hz","limits","caps")})
    return dict(body=body,sha256=digest(body))


def score(receipt,doc):
    b = receipt["body"]
    p = doc["protocol"]
    if (digest(b) != receipt["sha256"] or digest(p) != doc["protocol_sha256"]
            or p["models"] != [b["parent"],b["model"]] or p["sources"].get(chain.ADAPTED[0]) != chain.ADAPTED[1]
            or any(p[k] != v for k,v in b["protocol"].items())):
        raise ValueError("Changed frozen choice or evaluation protocol")
    designs = {}
    for wall,h in b["handoffs"].items():
        if h is None:
            continue
        start = h["start"]
        cells = {}
        designs[wall] = dict(identity=start["identity"],policies={b["model"]:cells})
        rows = [r for r in doc["rows"] if r["start"]["identity"] == start["identity"]]
        if not rows:
            continue
        row, = rows
        if row["start"] != start or start not in p["starts"] or p["predecessor_traces"][p["starts"].index(start)] != h["trace"]:
            raise ValueError("Wrong achieved fixture release")
        d = row["methods"]["isotropic"]
        if d["execution"] is None:
            if d["physical_passed"] is not None or (d["action"] or {}).get("command_m") is not None:
                raise ValueError("Verdict without execution")
            cells["strip"] = dict(status=d["status"],passed=None,measured=None,trace=None)
            continue
        key = digest(dict(start=start,command_m=d["action"]["command_m"],protocol_sha256=doc["protocol_sha256"]))
        if key != d["execution"]:
            raise ValueError("Wrong action witness")
        witness = row["executions"][key]
        if (witness["action"]["command_m"] != d["action"]["command_m"] or witness["assessment"]["passed"] != d["physical_passed"]
                or witness["start"] != start or witness["assessment"]["goal_m"] != p["selected_goal_m"]):
            raise ValueError("Detached fixture verdict")
        if witness["run"] is None:
            if d["physical_passed"] is not None:
                raise ValueError("Missing physical trace")
            cells["strip"] = dict(status=d["status"],passed=None,measured=None,trace=None)
        else:
            cells["strip"],_ = chain.inspect_motion(witness,start,p["selected_goal_m"])
    out = {}
    for name,choice in b["decisions"].items():
        frozen = choice["selected"]
        check = chain.prior.choose(dict(designs=designs),b["model"],choice["caps"],("strip",))
        best = check["selected"]
        status = "abstained" if frozen is None else check["designs"].get(frozen,{}).get("status","unassessed")
        full = all(w in check["designs"] and check["designs"][w]["status"] != "unassessed" for w in b["handoffs"])
        regret = (designs[frozen]["identity"]["mass_kg"]-designs[best]["identity"]["mass_kg"]
                  if status == "eligible" and full else None)
        out[name] = dict(frozen=frozen,status=status,target_only_oracle=best,oracle_complete=full,
                         mass_regret_kg=regret,target_feasible_after_abstention=bool(best) if frozen is None and full else None,
                         target_witnesses=check["designs"])
    return out


def audit(root=io.choice.ROOT):
    receipt = select(root)
    scores = score(receipt,io.read(root,chain.STRIP))
    return dict(schema="daedalus.micrometer_frozen_transfer.v1",selection=receipt,target_source=dict([chain.STRIP]),scores=scores,
                scope="Retrospective fixture-group split with archived budgets. Choice sees both approach motions only. "
                      "Target-only oracle assumes each achieved high-datum state is available; its feasible set does not "
                      "establish whole-chain feasibility. Fixture geometry differs; target and approach share state lineage.")


if __name__ == "__main__":
    print(io.choice.encoded(audit()),end="")
