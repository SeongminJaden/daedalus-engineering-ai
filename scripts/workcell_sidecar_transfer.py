"""Transfer archived tray corrections to other displacements and camera widths."""
import json
import numpy as np

from scripts.workcell_edge_sidecar import PARENT as REFERENCE, RINGS, decode, inputs, observations, read

PARENT = "9990a8775cebd71598a04a722380e77e228865dd2d0770375bd931748745b0a9"


def study():
    prior = json.loads(read("workcell-edge-sidecar-400.json", PARENT))
    reference = json.loads(read("workcell-edge-reference-400.json", REFERENCE))
    magnitudes = json.loads(read("workcell-edge-magnitude-400.json", reference["parent_sha256"]))
    rings = json.loads(read("workcell-ring-center-400.json",RINGS))
    digest,source,names,arms,export = inputs()
    if prior["parent_sha256"] != REFERENCE or rings["source_sha256"] != digest:
        raise ValueError("Different source or reference")
    refs = dict(source=[complex(*r["source_bias_um"]) for r in reference["rows"]], export=export)
    for step in (1,7):
        packet, = [bytes.fromhex(c["packet_hex"]) for c in prior["cases"] if c["step_um"]==step]
        corrections = decode(packet,digest,rings["export_sha256"])
        refs[f"step_{step}"] = [b+complex(*c) for b,c in zip(export,corrections,strict=True)]
    rows = []
    limit = reference["limit_um"]
    for width in (4096,2048):
        for distance in (20,24):
            totals = {k:dict(rigid=0,slip=0,contacts=0,disagreements=0) for k in refs}
            margins = dict(rigid=np.inf,slip=np.inf)
            rejected = []
            for angle in range(0,360,15):
                shift = distance*complex(np.round(np.exp(1j*np.deg2rad(angle)),14))
                withheld = []
                for tray,case,residual,hits in observations(width,shift,source,names,arms,[0j]*4,withheld=withheld):
                    gap = limit-abs(residual-refs["source"][tray])
                    margins[case] = min(margins[case],float(np.min(gap if case=="rigid" else -gap)))
                    for key,centres in refs.items():
                        accepted = abs(residual-centres[tray]) <= limit
                        totals[key][case] += int(accepted.sum())
                        totals[key]["contacts"] += int(hits[accepted].sum())
                        totals[key]["disagreements"] += int(np.count_nonzero(accepted != (gap>=0)))
                rejected.extend(dict(angle_deg=angle,phase_px=p) for p in withheld)
            if width==4096:
                control, = [r["trays"]["radial"] for r in magnitudes["rows"] if r["distance_um"]==distance]
                if any(totals["export"][k]!=sum(t[k] for t in control) for k in ("rigid","slip","contacts")):
                    raise ValueError("Export control changed")
            rows.append(dict(width_px=width, shift_um=distance, withheld_before_registration=rejected, source_margins_um=margins, scores=totals))
    return dict(schema="daedalus.workcell_sidecar_transfer.v1", parent_sha256=PARENT, rows=rows,
                scope="Frozen 1 and 7 µm packets on one Job 400 export. Each row has 24,576 rigid "
                      "and 24,576 slip phases. Disagreements count phase decisions against source. "
                      "Contacts count individual pins on accepted phases.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
