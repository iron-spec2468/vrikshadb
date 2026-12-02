"""Printable planting plan (PDF) for a chosen plot or set of states."""
import io
import math
from datetime import date
from xml.sax.saxutils import escape

from flask import Blueprint, Response, render_template, request
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import public as pub
from . import validators as v
from .db import tx

bp = Blueprint("plan", __name__)
GREEN = colors.HexColor("#1f4e3d")
MAX_TREES = 40


def parse_plot(text):
    """'lat,lng;lat,lng;...' -> list of (lat, lng) inside India, or None."""
    pts = []
    for pair in (text or "").split(";"):
        try:
            lat, lng = (float(x) for x in pair.split(","))
        except ValueError:
            return None
        if not (v.INDIA_LAT[0] <= lat <= v.INDIA_LAT[1] and v.INDIA_LON[0] <= lng <= v.INDIA_LON[1]):
            return None
        pts.append((lat, lng))
    return pts if 3 <= len(pts) <= 200 else None


def plot_geometry(pts):
    """(area in square metres, centre lat, centre lng) on a local metric projection."""
    lat0 = sum(p[0] for p in pts) / len(pts)
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110574
    xy = [(p[1] * kx, p[0] * ky) for p in pts]
    area = abs(sum(xy[j][0] * xy[i][1] - xy[i][0] * xy[j][1] for i, j in ((i, i - 1) for i in range(len(xy))))) / 2
    return area, lat0, sum(p[1] for p in pts) / len(pts)


def area_text(m2):
    return f"{m2 / 1e6:.2f} km2 ({m2 / 1e4:,.0f} ha)" if m2 >= 1e6 else f"{m2 / 1e4:.2f} ha ({m2:,.0f} m2)"


def filter_summary(args):
    items = []
    for key, label in (("habitat", "Habitat"), ("leaf", "Leaf type"), ("use", "Ayurvedic group"), ("max_height", "Maximum height (m)")):
        if args.get(key):
            items.append(f"{label}: {args.get(key)}")
    if args.getlist("status"):
        items.append("IUCN status: " + ", ".join(args.getlist("status")))
    for key, label in (("native", "Native and endemic only"), ("threatened", "Threatened only"), ("endemic", "Endemic only")):
        if args.get(key) == "1":
            items.append(label)
    return items or ["none"]


@bp.route("/plan.pdf")
def plan_pdf():
    pts = parse_plot(request.args.get("p"))
    with tx() as cur:
        states = pub._valid_states(cur, request.args.get("states"))
        if not states:
            return render_template("error.html", code=400, message="Choose a region or draw a plot first."), 400
        area, centre = (None, None)
        site = pub.site_from_args(request.args)
        if pts:
            area, clat, clng = plot_geometry(pts)
            centre = (clat, clng)
            site = (clat, clng)
        elevation, climate = pub.site_data(site)
        trees = pub.region_trees(cur, states, request.args, elevation, climate)
    shown = trees[:MAX_TREES]

    ss = getSampleStyleSheet()
    base = ParagraphStyle("b", parent=ss["Normal"], fontName="Helvetica", fontSize=9, leading=12)
    small = ParagraphStyle("s", parent=base, fontSize=7.6, leading=9.6)
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=20, textColor=GREEN, alignment=0, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=base, fontName="Helvetica-Bold", fontSize=11, textColor=GREEN, spaceBefore=10, spaceAfter=3)
    cell = ParagraphStyle("c", parent=base, fontSize=7.8, leading=9.6)

    def P(t, st=base):
        return Paragraph(t, st)

    story = [P("Planting plan", h1),
             P(f"VrikshaDB - generated {date.today().isoformat()}", small), Spacer(1, 8)]

    rows = [["Region", escape(", ".join(states))]]
    if pts:
        rows += [["Plot area", escape(area_text(area))], ["Plot centre", f"{centre[0]:.4f}, {centre[1]:.4f}"]]
    elif site:
        rows.append(["Site point", f"{site[0]:.4f}, {site[1]:.4f}"])
    if site:
        rows.append(["Elevation", f"{round(elevation)} m above sea level (Open-Meteo, Copernicus DEM)" if elevation is not None
                     else "not available (the elevation service could not be reached)"])
        rows.append(["Climate", f"mean annual rainfall {climate['rain_mm']} mm, mean annual temperature {climate['temp_c']} C "
                                f"({pub.CLIMATE_YEARS[0]}-{pub.CLIMATE_YEARS[1]} average, Open-Meteo ERA5)" if climate
                     else "not available (the climate service could not be reached)"])
    if pts:
        rows.append(["Plot outline", escape("; ".join(f"{a:.5f},{b:.5f}" for a, b in pts[:12])) + (" ..." if len(pts) > 12 else "")])
    rows.append(["Filters", escape("; ".join(filter_summary(request.args)))])
    rows.append(["Trees listed", f"{len(shown)} of {len(trees)} recorded in this region"])
    t = Table([[P(f"<b>{a}</b>", base), P(b, base)] for a, b in rows], colWidths=[3.2 * cm, 14.3 * cm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#b9c9c0")), ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e8f1ec")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story += [P("Site and selection", h2), t]

    if elevation is not None and climate:
        how = ("Trees are ranked by <b>fit</b> = 30% how widely they are recorded in the selected state(s), 20% how common they are, "
               "20% whether one of their habitat types covers the site elevation and 30% how closely the plot's rainfall and temperature match "
               "the rainfall and temperature range of their best habitat type.")
    elif elevation is not None:
        how = ("Trees are ranked by <b>fit</b> = 45% coverage of the state(s), 30% abundance and 25% habitat elevation match. "
               "Climate data was not available.")
    else:
        how = "Trees are ranked by <b>fit</b> = 60% coverage of the selected state(s) and 40% abundance. No plot elevation or climate was used."
    story += [P("How the trees were ranked", h2), P(how + " Introduced species keep 70% of their score so that native and endemic trees come first. "
                                                      "Habitat climate ranges are approximate class values for forest types, not tolerances measured for each species.")]

    head = ["#", "Tree", "IUCN", "Fit", "Elev.", "Climate", "Height", "Notes"]
    data = [[P(f"<b>{h}</b>", cell) for h in head]]
    for i, tr in enumerate(shown, start=1):
        name = f"<b>{escape(tr['common'])}</b><br/><i>{escape(tr['sci'])}</i>" + (f"<br/>{escape(tr['sanskrit'])} (Sanskrit)" if tr["sanskrit"] else "")
        notes = []
        if tr["endemic"]:
            notes.append("endemic")
        if tr["introduced"]:
            notes.append("introduced")
        notes += [escape(u) for u in tr["uses"]]
        elev = "-" if tr["elev_ok"] is None else ("yes" if tr["elev_ok"] else "no")
        clim = "-" if tr["climate_ok"] is None else f"{round(tr['climate_ok'] * 100)}%"
        data.append([P(str(i), cell), P(name, cell), P(tr["status"], cell), P(f"{tr['fit']}%", cell), P(elev, cell), P(clim, cell),
                     P(f"{tr['height']:g} m", cell), P(", ".join(notes) or "-", cell)])
    tt = Table(data, colWidths=[0.9 * cm, 5.1 * cm, 1.1 * cm, 1.4 * cm, 1.1 * cm, 1.6 * cm, 1.4 * cm, 4.9 * cm], repeatRows=1)
    tt.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#b9c9c0")), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9e8df")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f6faf8")])]))
    story += [P("Suggested trees", h2), tt if shown else P("No trees match these filters in the selected region.")]

    story += [P("Before planting", h2),
              P("&bull; This list is a <b>shortlist for further checking</b>, not a planting recommendation. It uses recorded presence, habitat elevation and "
                "regional climate only; it does <b>not</b> consider soil, slope, water, frost, shade, land rights or the trees already on the site.<br/>"
                "&bull; Visit the site and ask a local forester, nursery or botanical garden before choosing species.<br/>"
                "&bull; Prefer native and endemic trees. Introduced trees are ranked lower on purpose. Some introduced species are invasive.<br/>"
                "&bull; Threatened species (CR, EN, VU) should come from legal, documented nursery stock, never from the wild.<br/>"
                "&bull; Ayurvedic groups show traditional use only and are not medical advice.")]
    story += [P("Data sources", h2),
              P("Species, states, habitats and distribution: VrikshaDB (PostgreSQL), a student sample compiled from general botanical references and "
                "Ayurvedic tree groups; see the Sources page of the portal. IUCN categories: looked up from the IUCN Red List through Wikidata and GBIF; "
                "NE means no category was found. Elevation and climate: Open-Meteo (Copernicus DEM, ERA5). Verify any species on iucnredlist.org "
                "before citing it.", small)]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawString(1.6 * cm, 1.0 * cm, "VrikshaDB planting plan (student project; shortlist only)")
        canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"Page {doc.page}")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.7 * cm,
                      title="VrikshaDB planting plan", author="VrikshaDB").build(story, onFirstPage=footer, onLaterPages=footer)
    return Response(buf.getvalue(), mimetype="application/pdf",
                    headers={"Content-Disposition": "inline; filename=vrikshadb_planting_plan.pdf"})
