"""Generate a dimensioned SVG of the static transfer study's selected shaft blank."""
import argparse
from pathlib import Path

from scripts.check_transfer_holding import redesign_study, robust_fit_study


def render_shaft(data):
    study = robust_fit_study(data)
    scenario, = (s for s in study["scenarios"] if s["required_scale"] == 1.25)
    selected = scenario["selected"]
    if selected is None:
        raise ValueError("No shaft qualifies at the requested installation scale")
    stock = redesign_study(data)["baseline_inputs"]
    length = stock["length_m"]*1000
    density = stock["density_kg_m3"]
    od = selected["nominal_od_um"]/1000
    bore = selected["bore_um"]/1000
    od_tol = (max(stock["outer_diameter_limits_m"])-min(stock["outer_diameter_limits_m"]))*500
    bore_tol = (max(stock["inner_diameter_limits_m"])-min(stock["inner_diameter_limits_m"]))*500
    mass = selected["nominal_mass_kg"]*1000
    # Side view spans 600 SVG units. Section A–A is enlarged independently.
    sy,ey = 252,320
    half_od,half_bore = od*300/length,bore*300/length
    outer,inner = 97,97*bore/od
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 720" width="1120" height="720" role="img" aria-labelledby="title desc">
<title id="title">Transfer shaft blank — longitudinal view and transverse section</title>
<desc id="desc">A concentric through-bored blank, nominal length {length:g} mm, outside diameter {od:.3f} mm, bore {bore:.3f} mm. Section A–A shows the annular wall.</desc>
<defs>
 <pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M-2 2L2 -2M0 8L8 0M6 10L10 6" fill="none" stroke="#869bad" stroke-width="1"/></pattern>
 <marker id="arrow" orient="auto-start-reverse" viewBox="0 0 10 8" refX="10" refY="4" markerWidth="9" markerHeight="7"><path d="M0 0L10 4 0 8Z" fill="#31566b"/></marker>
 <style>
 text {{ font-family:Arial,Helvetica,sans-serif;fill:#203745 }} .label {{font-size:19px}} .small {{font-size:16px}} .head {{font-size:22px;font-weight:bold}} .line {{fill:none;stroke:#233845;stroke-width:2}} .axis {{fill:none;stroke:#607e8c;stroke-width:1.3;stroke-dasharray:15 4 3 4}} .guide {{fill:none;stroke:#617f8e;stroke-width:1.2}} .dim {{fill:none;stroke:#31566b;stroke-width:1.4;marker-start:url(#arrow);marker-end:url(#arrow)}}
 </style>
</defs>
<rect width="1120" height="720" fill="white"/><rect x="24" y="24" width="1072" height="672" fill="none" stroke="#84959b"/>
<text x="54" y="72" font-size="33" font-weight="bold">Transfer shaft blank</text>
<text x="54" y="104" class="label">105 N transverse load study · {scenario["required_scale"]:.2f}× installation tolerance</text>
<path d="M24 128H1096" class="guide"/>
<text x="55" y="167" class="head">Longitudinal view</text>
<rect id="side-outline" x="80" y="{sy-half_od:.6f}" width="600" height="{2*half_od:.6f}" class="line"/>
<path d="M80 {sy-half_bore:.6f}H680 M80 {sy+half_bore:.6f}H680" stroke="#506c7c" stroke-width="1.4" stroke-dasharray="8 5"/>
<path d="M58 {sy}H704" class="axis"/>
<path d="M380 209V295" class="axis"/><text x="370" y="200" class="small">A</text><text x="370" y="313" class="small">A</text>
<path d="M80 289V355 M680 289V355" class="guide"/><path d="M80 344H680" class="dim"/>
<rect x="321" y="329" width="118" height="27" fill="white"/><text x="380" y="350" text-anchor="middle" class="label">{length:g} nominal</text>
<text x="746" y="167" class="head">Section A–A</text><text x="746" y="194" class="small">Enlarged</text>
<circle cx="910" cy="{ey}" r="{outer}" fill="url(#hatch)" stroke="#233845" stroke-width="2"/>
<circle id="bore" cx="910" cy="{ey}" r="{inner:.6f}" fill="white" stroke="#233845" stroke-width="2"/>
<path d="M795 {ey}H1025 M910 207V432" class="axis"/>
<path d="M814 277H760L725 251" class="guide"/><circle cx="823" cy="277" r="2.8" fill="#31566b"/><path d="M814 277H823" class="guide"/>
<text x="690" y="235" class="small">OD</text>
<path d="M{910-inner:.6f} {ey}L780 365H720" class="guide"/><circle cx="{910-inner:.6f}" cy="{ey}" r="2.8" fill="#31566b"/><text x="717" y="389" class="small">Through bore</text>
<path d="M24 451H1096 M613 451V615 M24 615H1096" class="guide"/>
<text x="54" y="489" class="head">Dimensions in mm</text>
<text x="54" y="527" class="label">Outside diameter</text><text x="295" y="527" class="label">Ø{od:.3f} ± {od_tol:.3f}</text>
<text x="54" y="565" class="label">Through bore</text><text x="295" y="565" class="label">Ø{bore:.3f} ± {bore_tol:.3f}</text>
<text x="54" y="598" class="small">Length tolerance unspecified.</text>
<text x="642" y="489" class="head">Nominal mass properties</text>
<text x="642" y="527" class="label">Blank mass</text><text x="879" y="527" class="label">{mass:.3f} g</text>
<text x="642" y="565" class="label">Model density</text><text x="879" y="565" class="label">{density:,.0f} kg/m³</text>
<text x="54" y="649" class="small">Ideal smooth annulus. Threads, journals, end details, surface finish and material grade are unspecified.</text>
<text x="54" y="678" class="small">DAEDALUS · Manipulator transfer study</text><text x="1060" y="678" text-anchor="end" class="small">Research drawing · NTS</text>
</svg>
'''


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=root/"docs/physical_ai/transfer-shaft.svg")
    args = parser.parse_args()
    args.output.write_text(render_shaft(root/"docs/physical_ai"),encoding="utf-8")
