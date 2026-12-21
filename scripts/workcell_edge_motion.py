"""Ablate translation and rotation after freezing accepted marker-slip phases."""
import json
import numpy as np

from scripts.workcell_edge_contacts import CENTRE, fixture, load, native_gaps, observe, read, select

PARENT = "808a706dbcbcb7ec7fcedce8ca9cfd66aedf329b7bb7acc2b4b7bea1511d9aab"


def components(offset, turn):
    zero, identity = np.zeros_like(offset), np.ones_like(turn)
    return dict(full=(offset, turn), translation=(offset, identity), rotation=(zero, turn),
                x_only=(offset.real, identity), z_only=(1j*offset.imag, identity),
                subtract_known_slip=(offset-20, turn), nominal=(zero, identity))


def study():
    archive = json.loads(read("workcell-edge-contacts-400.json", PARENT))
    digest, names, arms, *_ = fixture()
    if digest != archive["source_sha256"]:
        raise ValueError("Source mismatch")
    source = load(read("complex-workcell-001.glb", digest))
    rows = []
    for row in archive["rows"]:
        slips = row["edge_slips"]
        if not slips:
            continue
        width, tray = row["width_px"], row["tray"]
        phases, points = observe(width,[20]*4)
        direct, _, centre, turn = select(points)
        indices = []
        for slip in slips:
            i, = np.flatnonzero((phases == slip["phase_px"]).all(axis=1))
            indices.append(i)
        if not direct[indices].all() or len(set(indices)) != len(slips):
            raise ValueError("Expected unique direct decisions")
        offset, turn = centre[indices]-CENTRE, turn[indices]
        original = np.zeros((len(slips),9), dtype=bool)
        for mask, slip in zip(original,slips,strict=True):
            mask[slip["contact_indices"]] = True
        scores = {}
        for key,(shift,rotation) in components(offset,turn).items():
            gaps = native_gaps(source,names,arms,tray,shift,rotation)
            contacts = gaps <= 0
            if key == "full" and not np.array_equal(contacts, original):
                raise ValueError("Archived contacts changed")
            scores[key] = dict(new_contacts=int((contacts & ~original).sum()),
                               removed_contacts=int((original & ~contacts).sum()),
                               contacts=int(contacts.sum()), contact_phases=int(contacts.any(axis=1).sum()),
                               min_gap_um=float(gaps.min()), contacts_per_phase=contacts.sum(axis=1).tolist())
        rows.append(dict(width_px=width, tray=tray, scores=scores, phase_px=phases[indices].tolist(),
                         centre_xz_um=np.column_stack((offset.real,offset.imag)).tolist(),
                         angle_urad=(np.angle(turn)*1e6).tolist()))
    return dict(schema="daedalus.workcell_edge_motion.v1", parent_sha256=PARENT, rows=rows,
                scope="Synthetic commands on native bores. Accepted phases fixed before ablation. "
                      "Subtracting the known 20 µm X shift uses synthetic ground truth.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
