"""Append one digest-linked replay batch to a frozen exact-coordinate evidence index."""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass

from . import embodiment_wall_profile_evidence as v1


@dataclass(frozen=True)
class Batch:
    version: int
    parent_file: str
    parent_sha: str
    primary_file: str
    primary_sha: str
    station: str
    task_sha: str
    wall_mm: float
    cells: tuple
    role: str = "wall_transfer"

    def load(self):
        parent=v1.ref.frozen(self.parent_file,self.parent_sha)
        primary=v1.ref.frozen(self.primary_file,self.primary_sha)
        name="embodiment-wall-lower-endpoint-v1.json"
        control=v1.ref.frozen(name,parent["sources"][name])
        return self.extend(parent,primary,control)

    def extend(self,parent,primary,control):
        if (parent["schema"] != f"daedalus.wall_profile_evidence.v{self.version-1}" or
            primary["source_sha256"].get(self.parent_file)!=self.parent_sha or
            primary["source_sha256"].get("embodiment-wall-lower-endpoint-v1.json")!=parent["sources"]["embodiment-wall-lower-endpoint-v1.json"] or
            primary["split"]!=parent["split"] or primary["task_sha256"]!=self.task_sha or
            primary["task_id"]!=self.station or primary["physical_wall_mm"]!=self.wall_mm or
            primary["fractions"]!=parent["fractions"] or primary["limits"]!=parent["limits"]):
            raise ValueError("Incompatible parent or primary evidence")
        cases=primary["cases"]
        if not cases or sorted((c["assignment"],c["velocity_phase"]) for c in cases)!=sorted(self.cells):
            raise ValueError("Unexpected batch coordinates")
        result=deepcopy(parent)
        for c in cases:
            name=c["assignment"]
            record=v1.query(result,self.station,self.wall_mm,name,c["velocity_phase"])
            if record["status"]!="unknown" or record["source_file"] is not None:
                raise ValueError("Attempt to replace a previously assessed cell")
            trial=c["trial"]
            score=v1.midpoint.upper.matrix.phase.prior.factorial.pair.prior.matrix.cell(0 if name=="matched" else -20,trial,control)
            if c["verdict"]["all_pass"]!=score["passed"]:
                raise ValueError("Archived pass disagrees with replayed checks")
            record.update(status="pass" if score["passed"] else "fail",evidence_role=self.role,
                          metrics=v1.midpoint.metrics(trial),failure_reasons=score["failure_reasons"],
                          source_file=self.primary_file,source_sha256=self.primary_sha)
        counts=Counter(row["status"] for row in result["records"])
        result.update(schema=f"daedalus.wall_profile_evidence.v{self.version}",parent_file=self.parent_file,parent_sha256=self.parent_sha,
                      counts={k:counts[k] for k in ("pass","fail","unknown")})
        result["sources"][self.primary_file]=self.primary_sha
        return result
