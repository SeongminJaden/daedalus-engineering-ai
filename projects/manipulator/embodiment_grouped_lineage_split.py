"""Audit fixture and commissioning independence across three versioned episode exports."""
import re
from . import embodiment_indicator_plunger_coverage as files

PINS=(("embodiment-cube-drive-dataset-v1.json","2354f7fdfbfced6869cc493c89028b1ca21262502822d22914322ab243c1ae6d"),
      ("embodiment-gasket-decision-dataset-v1.json","93bbcc8ed0f26948ff78deb4d31428e35ff1f853925296de99dbf3003058d6d5"),
      ("embodiment-locking-collar-dataset-v1.json","7c5d490989ad5d97ad61ea8360b95d1637878cfeaa1b935c679c288d0e1bb2b0"))


def records(root):
    cube,gasket,collar=[files.read(root,pin) for pin in PINS]
    if any(d["training_permitted"] is not False for d in (cube,gasket,collar)):
        raise ValueError("Unexpected source usage")
    rows=[]
    def add(src,e,family,role,release,commission,marks):
        rows.append(dict(id=e["id"],source=src,family=family,source_role=role,release=release,
                         commission=commission,marks=marks))
    for e in cube["episodes"]:
        x=e["inputs"]
        add(PINS[0][0],e,x["task"],e["role"],x["start_sha256"],x["commissioning_traces"],
            [(m["status"],m["trace_sha256"]) for m in e["outputs"]["marks"]])
    for e in gasket["episodes"].values():
        g=gasket["commissioning_groups"][e["inputs"]["commissioning_group"]]
        add(PINS[1][0],e,"gasket",gasket["role"],g["release_sha256"],g["traces"],
            [(m["status"],m["trace_sha256"]) for m in e["marks"]])
    for e in collar["episodes"].values():
        x=e["identity"]
        marks=[(m["status"],collar["executions"][m["execution_id"]]["trace_sha256"] if m["execution_id"] else None)
               for m in e["marks"]]
        add(PINS[2][0],e,"locking_collar","prospective_evaluation",x["start_sha256"],x["commissioning_traces"],marks)
    return rows


def grouped(rows,independent_commissioning):
    """Return connected components; every shared protected key must stay within one fold."""
    if not rows or len({r["id"] for r in rows})!=len(rows):
        raise ValueError("Empty or duplicate episode roster")
    owners={}
    parent={r["id"]:r["id"] for r in rows}
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    for r in rows:
        if not r["family"] or not r["commission"] or not r["marks"]:
            raise ValueError("Missing provenance")
        tokens=[("family",r["family"])]
        hashes=[("release",r["release"]),*[("trace",h) for h in r["commission"]]]
        for status,h in r["marks"]:
            if h is None:
                if status not in ("abstained","blocked","excluded","ik_failed"):
                    raise ValueError("Missing execution trace")
            else:
                if status in ("abstained","blocked","excluded","ik_failed"):
                    raise ValueError("Unexpected execution trace")
                hashes.append(("trace",h))
                tokens.append(("trace",h))
        if any(not isinstance(h,str) or not re.fullmatch("[0-9a-f]{64}",h) for _,h in hashes):
            raise ValueError("Incomplete hash lineage")
        if independent_commissioning:
            tokens.extend(hashes)
        for token in tokens:
            owner=owners.setdefault(token,r["id"])
            parent[root(r["id"])]=root(owner)
    groups={}
    for r in rows:
        groups.setdefault(root(r["id"]),[]).append(r["id"])
    components=sorted(sorted(ids) for ids in groups.values())
    folds=[]
    for hold in components if len(components)>1 else []:
        other=sorted(set(parent)-set(hold))
        release=lambda ids:{r["release"] for r in rows if r["id"] in ids}
        folds.append(dict(development_ids=other,evaluation_ids=hold,
                          shared_release_sha256=sorted(release(other)&release(hold))))
    return dict(components=components,folds=folds,status="available" if folds else "no_disjoint_nonempty_fold")


def audit(root=files.choice.ROOT):
    rows=records(root)
    return dict(schema="daedalus.grouped_lineage_split.v1",sources=dict(PINS),training_permitted=False,
                records=rows,fixture_and_task_trace=grouped(rows,False),also_independent_commissioning=grouped(rows,True),
                scope="Retrospective evaluation-only manifests. Source roles retained. These folds confer no fitting permission.")


if __name__=="__main__":
    print(files.choice.encoded(audit()),end="")
