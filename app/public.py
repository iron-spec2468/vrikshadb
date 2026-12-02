"""Public (visitor) pages: catalogue, species page, compare, dashboard, map, observations, reports."""
import csv
import io
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from flask import (Blueprint, Response, current_app, flash, jsonify, redirect, render_template, request,
                   send_from_directory, url_for)

from . import mongo, validators as v
from .db import tx

bp = Blueprint("public", __name__)

THREATENED = ("CR", "EN", "VU")
ABUNDANCE_WEIGHT = {"Common": 3, "Occasional": 2, "Rare": 1}
SORTS = {
    "name": "o.common_name",
    "family": "o.family_name, o.common_name",
    "status": "CASE o.iucn_code WHEN 'CR' THEN 1 WHEN 'EN' THEN 2 WHEN 'VU' THEN 3 WHEN 'NT' THEN 4 WHEN 'LC' THEN 5 "
              "WHEN 'DD' THEN 6 ELSE 7 END, o.common_name",
    "height": "o.max_height_m DESC, o.common_name",
}


def lookups(cur):
    cur.execute("SELECT family_id, family_name FROM plant_family ORDER BY family_name")
    families = cur.fetchall()
    cur.execute("SELECT status_id, iucn_code, category_name FROM conservation_status ORDER BY status_id")
    statuses = cur.fetchall()
    cur.execute("SELECT region_id, state_name FROM region ORDER BY state_name")
    regions = cur.fetchall()
    cur.execute("SELECT habitat_id, habitat_type FROM habitat ORDER BY habitat_type")
    habitats = cur.fetchall()
    return {"families": families, "statuses": statuses, "regions": regions, "habitats": habitats}


def like_escape(text):
    return "%" + re.sub(r"([\\%_])", r"\\\1", text) + "%"


@bp.route("/")
def home():
    with tx() as cur:
        cur.execute("SELECT count(*) AS n FROM species")
        n_species = cur.fetchone()["n"]
        cur.execute("SELECT count(*) AS n FROM species WHERE is_endemic")
        n_endemic = cur.fetchone()["n"]
        cur.execute("SELECT count(DISTINCT species_id) AS n FROM threatened_species_by_state")
        n_threat = cur.fetchone()["n"]
        cur.execute("SELECT count(*) AS n FROM region")
        n_states = cur.fetchone()["n"]
        cur.execute("SELECT count(*) AS n FROM species_distribution")
        n_links = cur.fetchone()["n"]
        cur.execute("""SELECT o.*, ph.image_url AS photo FROM species_overview o LEFT JOIN species_photo ph ON ph.species_id = o.species_id
                       WHERE o.iucn_code IN ('CR','EN') ORDER BY (ph.image_url IS NULL), o.iucn_code, o.common_name LIMIT 6""")
        featured = cur.fetchall()
    counts, mongo_ok = mongo.counts()
    return render_template("home.html", n_species=n_species, n_endemic=n_endemic, n_threat=n_threat, n_states=n_states,
                           n_links=n_links, featured=featured, mongo_counts=counts, mongo_ok=mongo_ok)


@bp.route("/species")
def species_list():
    args = request.args
    with tx() as cur:
        lk = lookups(cur)
        where, params, applied = [], [], {}
        q = (args.get("q") or "").strip()[:60]
        if q:
            like = like_escape(q)
            where.append("(o.scientific_name ILIKE %s OR o.common_name ILIKE %s OR EXISTS (SELECT 1 FROM "
                         "species_local_name n WHERE n.species_id = o.species_id AND n.local_name ILIKE %s))")
            params += [like, like, like]
        applied["q"] = q
        fam = args.get("family", "")
        if fam in [f["family_name"] for f in lk["families"]]:
            where.append("o.family_name = %s"); params.append(fam)
        else:
            fam = ""
        applied["family"] = fam
        st = args.get("status", "")
        if st in [x["iucn_code"] for x in lk["statuses"]]:
            where.append("o.iucn_code = %s"); params.append(st)
        else:
            st = ""
        applied["status"] = st
        state = args.get("state", "")
        if state in [r["state_name"] for r in lk["regions"]]:
            where.append("EXISTS (SELECT 1 FROM species_distribution d JOIN region r ON r.region_id = d.region_id "
                         "WHERE d.species_id = o.species_id AND r.state_name = %s)"); params.append(state)
        else:
            state = ""
        applied["state"] = state
        hab = args.get("habitat", "")
        if hab in [h["habitat_type"] for h in lk["habitats"]]:
            where.append("EXISTS (SELECT 1 FROM species_habitat sh JOIN habitat h ON h.habitat_id = sh.habitat_id "
                         "WHERE sh.species_id = o.species_id AND h.habitat_type = %s)"); params.append(hab)
        else:
            hab = ""
        applied["habitat"] = hab
        end = args.get("endemic", "")
        if end in ("yes", "no"):
            where.append("o.is_endemic = %s"); params.append(end == "yes")
        else:
            end = ""
        applied["endemic"] = end
        leaf = args.get("leaf", "")
        if leaf in v.LEAF_TYPES:
            where.append("o.leaf_type = %s"); params.append(leaf)
        else:
            leaf = ""
        applied["leaf"] = leaf
        cur.execute("SELECT DISTINCT formulation FROM species_traditional_use ORDER BY formulation")
        formulations = [r["formulation"] for r in cur.fetchall()]
        use = args.get("use", "")
        if use == "any":
            where.append("EXISTS (SELECT 1 FROM species_traditional_use u WHERE u.species_id = o.species_id)")
        elif use in formulations:
            where.append("EXISTS (SELECT 1 FROM species_traditional_use u WHERE u.species_id = o.species_id AND u.formulation = %s)")
            params.append(use)
        else:
            use = ""
        applied["use"] = use
        sort = args.get("sort", "name")
        sort = sort if sort in SORTS else "name"
        view = args.get("view", "cards")
        view = view if view in ("cards", "table") else "cards"
        sql_text = "SELECT o.*, ph.image_url AS photo FROM species_overview o LEFT JOIN species_photo ph ON ph.species_id = o.species_id"
        if where:
            sql_text += " WHERE " + " AND ".join(where)
        cur.execute(sql_text + " ORDER BY " + SORTS[sort], params)
        rows = cur.fetchall()
    return render_template("species_list.html", rows=rows, lk=lk, f=applied, leaf_types=v.LEAF_TYPES, sort=sort, view=view,
                           formulations=formulations, filtered=any(applied.values()))


def _image_exists(url):
    if url.startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):   # a real photograph on Wikimedia Commons
        return True
    if url.startswith("/uploads/"):
        return (Path(current_app.config["UPLOAD_DIR"]) / url[len("/uploads/"):]).is_file()
    if url.startswith("/static/"):
        return (Path(current_app.static_folder) / url[len("/static/"):]).is_file()
    return False


@bp.route("/uploads/<path:name>")
def uploaded(name):
    return send_from_directory(current_app.config["UPLOAD_DIR"], name)


@bp.route("/species/<int:sid>")
def species_detail(sid):
    with tx() as cur:
        cur.execute("""SELECT s.*, f.family_name, f.order_name, cs.iucn_code, cs.category_name
                       FROM species s JOIN plant_family f ON f.family_id = s.family_id
                       JOIN conservation_status cs ON cs.status_id = s.status_id WHERE s.species_id = %s""", (sid,))
        sp = cur.fetchone()
        if not sp:
            return render_template("error.html", code=404, message="Species not found."), 404
        cur.execute("SELECT local_name, language FROM species_local_name WHERE species_id = %s ORDER BY language", (sid,))
        names = cur.fetchall()
        cur.execute("""SELECT r.state_name, r.biogeographic_zone, d.abundance, d.nativity FROM species_distribution d
                       JOIN region r ON r.region_id = d.region_id WHERE d.species_id = %s ORDER BY r.state_name""", (sid,))
        states = cur.fetchall()
        cur.execute("""SELECT h.habitat_type, h.climate, h.elevation_range FROM species_habitat sh
                       JOIN habitat h ON h.habitat_id = sh.habitat_id WHERE sh.species_id = %s ORDER BY h.habitat_type""", (sid,))
        habitats = cur.fetchall()
        cur.execute("SELECT image_no, image_url, plant_part, credit, source_url FROM species_image WHERE species_id = %s ORDER BY image_no DESC", (sid,))
        all_images = [dict(i, exists=_image_exists(i["image_url"])) for i in cur.fetchall()]
        images = [i for i in all_images if i["exists"]]                 # placeholders without a file are not shown
        photo = next((i for i in images if i["image_no"] == 10), None)
        cur.execute("SELECT added_from, reference, iucn_source FROM species_provenance WHERE species_id = %s", (sid,))
        prov = cur.fetchone()
        cur.execute("SELECT region_id, state_name FROM region")
        rname = {r["region_id"]: r["state_name"] for r in cur.fetchall()}
        cur.execute("""SELECT species_id, common_name FROM species_overview
                       WHERE family_name = %s AND species_id <> %s ORDER BY common_name LIMIT 6""", (sp["family_name"], sid))
        relatives = cur.fetchall()
        cur.execute("""SELECT formulation, source_text, part_used, note FROM species_traditional_use
                       WHERE species_id = %s ORDER BY formulation DESC, source_text""", (sid,))
        uses = cur.fetchall()
    obs, obs_ok = mongo.observations_for(sid)
    sights, sg_ok = mongo.sightings_for(sid)
    for o in obs:
        o["state"] = rname.get(o.get("region_id"), "?")
    for g in sights:
        g["state"] = rname.get(g.get("region_id"), "?")
    month_order = {m: i for i, m in enumerate(mongo.MONTHS)}
    sights.sort(key=lambda g: (g.get("year", 0), month_order.get(g.get("month"), 0)))
    return render_template("species_detail.html", sp=sp, names=names, states=states, habitats=habitats, images=images,
                           obs=obs, sights=sights, mongo_ok=obs_ok and sg_ok, relatives=relatives, uses=uses, photo=photo, prov=prov)


@bp.route("/compare")
def compare():
    with tx() as cur:
        cur.execute("SELECT species_id, common_name FROM species ORDER BY common_name")
        choices = cur.fetchall()
        valid = {c["species_id"] for c in choices}
        ids = []
        for raw in request.args.getlist("id"):
            if raw.isdigit() and int(raw) in valid and int(raw) not in ids:
                ids.append(int(raw))
        ids = ids[:3]
        cards = []
        for sid in ids:
            cur.execute("""SELECT o.*, s.flowering_season, s.ecological_importance FROM species_overview o
                           JOIN species s ON s.species_id = o.species_id WHERE o.species_id = %s""", (sid,))
            c = cur.fetchone()
            cur.execute("""SELECT r.state_name FROM species_distribution d JOIN region r ON r.region_id = d.region_id
                           WHERE d.species_id = %s ORDER BY r.state_name""", (sid,))
            c["states"] = [r["state_name"] for r in cur.fetchall()]
            cur.execute("""SELECT h.habitat_type FROM species_habitat sh JOIN habitat h ON h.habitat_id = sh.habitat_id
                           WHERE sh.species_id = %s ORDER BY h.habitat_type""", (sid,))
            c["habitats"] = [r["habitat_type"] for r in cur.fetchall()]
            cards.append(c)
    return render_template("compare.html", choices=choices, ids=ids, cards=cards)


@bp.route("/dashboard")
def dashboard():
    with tx() as cur:
        cur.execute("SELECT count(*) AS n FROM species")
        total = cur.fetchone()["n"]
        cur.execute("SELECT count(*) AS n FROM species WHERE is_endemic")
        endemic = cur.fetchone()["n"]
        cur.execute("SELECT count(DISTINCT species_id) AS n FROM threatened_species_by_state")
        threatened = cur.fetchone()["n"]
        cur.execute("""SELECT r.state_name, r.biogeographic_zone, count(d.species_id) AS species,
                         count(*) FILTER (WHERE d.nativity = 'Endemic') AS endemic,
                         count(*) FILTER (WHERE d.nativity = 'Native') AS native
                       FROM region r LEFT JOIN species_distribution d ON d.region_id = r.region_id
                       GROUP BY r.region_id, r.state_name, r.biogeographic_zone
                       ORDER BY species DESC, r.state_name LIMIT 12""")
        richness = cur.fetchall()
        cur.execute("""SELECT cs.iucn_code, cs.category_name, count(s.species_id) AS species
                       FROM conservation_status cs LEFT JOIN species s ON s.status_id = cs.status_id
                       GROUP BY cs.status_id, cs.iucn_code, cs.category_name ORDER BY cs.status_id""")
        by_status = cur.fetchall()
        cur.execute("""SELECT state_name, count(*) AS threatened FROM threatened_species_by_state
                       GROUP BY state_name ORDER BY threatened DESC, state_name LIMIT 5""")
        threat_states = cur.fetchall()
        cur.execute("SELECT nativity, count(*) AS n FROM species_distribution GROUP BY nativity ORDER BY nativity")
        nativity = cur.fetchall()
        cur.execute("""SELECT f.family_name, count(*) AS species FROM species s JOIN plant_family f ON f.family_id = s.family_id
                       GROUP BY f.family_id, f.family_name ORDER BY species DESC, f.family_name LIMIT 8""")
        top_families = cur.fetchall()
    per_month, ok1 = mongo.sightings_per_month()
    obs, ok2 = mongo.all_observations()
    return render_template("dashboard.html", total=total, endemic=endemic, threatened=threatened, richness=richness,
                           by_status=by_status, threat_states=threat_states, nativity=nativity, per_month=per_month,
                           top_families=top_families, n_obs=len(obs), mongo_ok=ok1 and ok2,
                           max_rich=max([r["species"] for r in richness] or [1]),
                           max_status=max([r["species"] for r in by_status] or [1]) or 1,
                           max_family=max([r["species"] for r in top_families] or [1]),
                           max_month=max([n for _, n in per_month] or [1]) or 1)


# ------------------------------------------------------------------ map and region selection
@bp.route("/map")
def map_page():
    with tx() as cur:
        lk = lookups(cur)
        cur.execute("SELECT DISTINCT formulation FROM species_traditional_use ORDER BY formulation")
        formulations = [r["formulation"] for r in cur.fetchall()]
    return render_template("map.html", lk=lk, leaf_types=v.LEAF_TYPES, formulations=formulations)


@bp.route("/api/map.json")
def map_data():
    """State statistics (PostgreSQL) and field-observation points (MongoDB) for the map."""
    with tx() as cur:
        cur.execute("""SELECT r.region_id, r.state_name, r.geographic_zone, r.biogeographic_zone,
                         count(d.species_id) AS species,
                         count(*) FILTER (WHERE d.nativity = 'Endemic') AS endemic,
                         count(*) FILTER (WHERE cs.iucn_code IN ('CR','EN','VU')) AS threatened
                       FROM region r LEFT JOIN species_distribution d ON d.region_id = r.region_id
                       LEFT JOIN species s ON s.species_id = d.species_id
                       LEFT JOIN conservation_status cs ON cs.status_id = s.status_id
                       GROUP BY r.region_id, r.state_name, r.geographic_zone, r.biogeographic_zone""")
        states = [{"state": r["state_name"], "zone": r["geographic_zone"], "biozone": r["biogeographic_zone"],
                   "species": r["species"], "endemic": r["endemic"], "threatened": r["threatened"]} for r in cur.fetchall()]
        cur.execute("SELECT species_id, common_name FROM species")
        names = {r["species_id"]: r["common_name"] for r in cur.fetchall()}
        cur.execute("SELECT region_id, state_name FROM region")
        rname = {r["region_id"]: r["state_name"] for r in cur.fetchall()}
    obs, ok = mongo.all_observations()
    points = [{"lat": o["gps"][0], "lon": o["gps"][1], "species": names.get(o.get("species_id"), "?"),
               "species_id": o.get("species_id"), "state": rname.get(o.get("region_id"), ""),
               "observer": o.get("observer", ""), "date": o.get("date", ""), "notes": o.get("notes", "")}
              for o in obs if o.get("gps") and len(o["gps"]) == 2]
    return jsonify({"states": states, "observations": points, "mongo_ok": ok})


@bp.route("/api/species_names")
def species_names():
    with tx() as cur:
        cur.execute("SELECT species_id, common_name, scientific_name FROM species ORDER BY common_name")
        return jsonify([{"id": r["species_id"], "common": r["common_name"], "sci": r["scientific_name"]} for r in cur.fetchall()])


@bp.route("/api/species/<int:sid>/states")
def species_states(sid):
    """Where one species grows (for the map's 'where does it grow?' finder)."""
    with tx() as cur:
        cur.execute("""SELECT o.species_id, o.common_name, o.scientific_name, o.family_name, o.iucn_code, o.is_endemic
                       FROM species_overview o WHERE o.species_id = %s""", (sid,))
        sp = cur.fetchone()
        if not sp:
            return jsonify({"error": "not found"}), 404
        cur.execute("""SELECT r.state_name, d.abundance, d.nativity FROM species_distribution d
                       JOIN region r ON r.region_id = d.region_id WHERE d.species_id = %s ORDER BY r.state_name""", (sid,))
        return jsonify({"species": {"id": sp["species_id"], "common": sp["common_name"], "sci": sp["scientific_name"],
                                    "family": sp["family_name"], "status": sp["iucn_code"], "endemic": sp["is_endemic"]},
                        "states": [{"state": r["state_name"], "abundance": r["abundance"], "nativity": r["nativity"]}
                                   for r in cur.fetchall()]})


_ELEVATION_CACHE = {}


def site_from_args(args):
    """A (lat, lon) pair inside India from the request, or None."""
    try:
        lat, lon = float(args.get("lat", "")), float(args.get("lon", ""))
    except ValueError:
        return None
    return (lat, lon) if v.INDIA_LAT[0] <= lat <= v.INDIA_LAT[1] and v.INDIA_LON[0] <= lon <= v.INDIA_LON[1] else None


def fetch_elevation(lat, lon):
    """Elevation in metres of a point, from the free Open-Meteo elevation API (Copernicus DEM). None if unavailable.
    Only the plot centre is sent, rounded to about 100 m."""
    key = (round(lat, 3), round(lon, 3))
    if key in _ELEVATION_CACHE:
        return _ELEVATION_CACHE[key]
    try:
        url = "https://api.open-meteo.com/v1/elevation?" + urllib.parse.urlencode({"latitude": key[0], "longitude": key[1]})
        req = urllib.request.Request(url, headers={"User-Agent": "vrikshadb-student-project"})
        with urllib.request.urlopen(req, timeout=4) as r:
            value = float(json.load(r)["elevation"][0])
    except Exception:
        return None
    _ELEVATION_CACHE[key] = value
    return value


def site_data(site):
    """(elevation, climate) of a plot centre, fetched in parallel; (None, None) when there is no plot."""
    if not site:
        return None, None
    with ThreadPoolExecutor(max_workers=2) as pool:
        e, c = pool.submit(fetch_elevation, *site), pool.submit(fetch_climate, *site)
        return e.result(), c.result()


_CLIMATE_CACHE = {}
CLIMATE_YEARS = (2018, 2022)


def fetch_climate(lat, lon):
    """Mean annual rainfall (mm) and mean annual temperature (deg C) of a point, averaged over 2018-2022 from the free
    Open-Meteo archive (ERA5 reanalysis). Returns {"rain_mm", "temp_c", "years"} or None if the service cannot be reached."""
    key = (round(lat, 2), round(lon, 2))
    if key in _CLIMATE_CACHE:
        return _CLIMATE_CACHE[key]
    try:
        params = {"latitude": key[0], "longitude": key[1], "start_date": f"{CLIMATE_YEARS[0]}-01-01", "end_date": f"{CLIMATE_YEARS[1]}-12-31",
                  "daily": "temperature_2m_mean,precipitation_sum", "timezone": "UTC"}
        req = urllib.request.Request("https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode(params),
                                     headers={"User-Agent": "vrikshadb-student-project"})
        with urllib.request.urlopen(req, timeout=12) as r:
            daily = json.load(r)["daily"]
        rain = [x for x in daily["precipitation_sum"] if x is not None]
        temp = [x for x in daily["temperature_2m_mean"] if x is not None]
        years = CLIMATE_YEARS[1] - CLIMATE_YEARS[0] + 1
        if len(rain) < 365 or len(temp) < 365:
            return None
        value = {"rain_mm": round(sum(rain) / years), "temp_c": round(sum(temp) / len(temp), 1), "years": years}
    except Exception:
        return None
    _CLIMATE_CACHE[key] = value
    return value


RAIN_TOLERANCE_MM = 400        # a habitat's rainfall score falls from 1 to 0 over this many mm outside its range
TEMP_TOLERANCE_C = 4.0         # ... and its temperature score over this many degrees outside its range


def _range_score(x, lo, hi, tol):
    if lo is None or hi is None:
        return None
    lo, hi = float(lo), float(hi)                      # NUMERIC columns arrive as Decimal
    d = lo - x if x < lo else (x - hi if x > hi else 0)
    return max(0.0, 1 - d / tol)


def climate_score(clim, habitat):
    """0..1: how well a habitat type's rainfall and temperature range fits the plot climate (the weaker of the two)."""
    rs = _range_score(clim["rain_mm"], habitat["rain_min_mm"], habitat["rain_max_mm"], RAIN_TOLERANCE_MM)
    ts = _range_score(clim["temp_c"], habitat["temp_min_c"], habitat["temp_max_c"], TEMP_TOLERANCE_C)
    parts = [p for p in (rs, ts) if p is not None]
    return min(parts) if parts else None


def _elevation_range(text):
    m = re.fullmatch(r"(\d+)-(\d+) m", text or "")
    return (int(m.group(1)), int(m.group(2))) if m else None


def region_trees(cur, states, args, elevation=None, climate=None):
    """Species recorded in the chosen states, ranked by a transparent fit score.

    Without site data:           fit = 100 * (0.60 coverage + 0.40 abundance)
    With elevation only:         fit = 100 * (0.45 coverage + 0.30 abundance + 0.25 elevation_match)
    With elevation and climate:  fit = 100 * (0.30 coverage + 0.20 abundance + 0.20 elevation_match + 0.30 climate_match)
    With climate only:           fit = 100 * (0.40 coverage + 0.25 abundance + 0.35 climate_match)
    coverage = share of the chosen states in which the species is recorded; abundance = its average abundance weight
    (Common 3, Occasional 2, Rare 1; 0 where absent) divided by 3; elevation_match = 1 when one of the species' habitat types
    covers the site elevation, else 0; climate_match = the best habitat of the species, scored 0..1 by how close the plot's
    mean annual rainfall and temperature (2018-2022, ERA5) are to that habitat's rainfall and temperature range (the weaker of
    the two; the score falls to 0 at 400 mm or 4 degrees outside the range). Habitat climate ranges are approximate class values
    for forest types, not species-specific tolerances. A species that is only introduced in the chosen states keeps 70% of its
    score, so native and endemic trees rank first. There is no soil, slope or frost model."""
    where, params = ["r.state_name = ANY(%s)"], [states]
    use = args.get("use", "")
    if use == "any":
        where.append("EXISTS (SELECT 1 FROM species_traditional_use u WHERE u.species_id = s.species_id)")
    elif use:
        where.append("EXISTS (SELECT 1 FROM species_traditional_use u WHERE u.species_id = s.species_id AND u.formulation = %s)")
        params.append(use)
    habitat = args.get("habitat", "")
    if habitat:
        where.append("EXISTS (SELECT 1 FROM species_habitat sh JOIN habitat h ON h.habitat_id = sh.habitat_id "
                     "WHERE sh.species_id = s.species_id AND h.habitat_type = %s)")
        params.append(habitat)
    statuses = [x for x in args.getlist("status") if x in ("CR", "EN", "VU", "NT", "LC", "DD", "NE", "EW", "EX")]
    if statuses:
        where.append("cs.iucn_code = ANY(%s)"); params.append(statuses)
    if args.get("threatened") == "1":
        where.append("cs.iucn_code IN ('CR','EN','VU')")
    leaf = args.get("leaf", "")
    if leaf in v.LEAF_TYPES:
        where.append("s.leaf_type = %s"); params.append(leaf)
    if args.get("native") == "1":
        where.append("d.nativity <> 'Introduced'")
    if args.get("endemic") == "1":
        where.append("s.is_endemic")
    try:
        max_h = float(args.get("max_height", ""))
        where.append("s.max_height_m <= %s"); params.append(max_h)
    except ValueError:
        pass
    cur.execute(f"""SELECT s.species_id, s.common_name, s.scientific_name, f.family_name, cs.iucn_code, s.is_endemic,
                           s.max_height_m, s.leaf_type, count(*) AS n_states,
                           sum(CASE d.abundance WHEN 'Common' THEN 3 WHEN 'Occasional' THEN 2 ELSE 1 END) AS ab_sum,
                           bool_and(d.nativity = 'Introduced') AS introduced_only
                    FROM species s JOIN plant_family f ON f.family_id = s.family_id
                    JOIN conservation_status cs ON cs.status_id = s.status_id
                    JOIN species_distribution d ON d.species_id = s.species_id
                    JOIN region r ON r.region_id = d.region_id
                    WHERE {' AND '.join(where)}
                    GROUP BY s.species_id, s.common_name, s.scientific_name, f.family_name, cs.iucn_code, s.is_endemic,
                             s.max_height_m, s.leaf_type""", params)
    rows = cur.fetchall()
    ids = [r["species_id"] for r in rows]
    hab, sanskrit, uses, photos = {}, {}, {}, {}
    if ids:
        cur.execute("""SELECT sh.species_id, h.habitat_type, h.elevation_range, h.rain_min_mm, h.rain_max_mm, h.temp_min_c, h.temp_max_c
                       FROM species_habitat sh JOIN habitat h ON h.habitat_id = sh.habitat_id WHERE sh.species_id = ANY(%s)
                       ORDER BY h.habitat_type""", (ids,))
        for r in cur.fetchall():
            hab.setdefault(r["species_id"], []).append((r["habitat_type"], _elevation_range(r["elevation_range"]), r))
        cur.execute("SELECT species_id, image_url FROM species_photo WHERE species_id = ANY(%s)", (ids,))
        photos = {r["species_id"]: r["image_url"] for r in cur.fetchall()}
        cur.execute("SELECT species_id, local_name FROM species_local_name WHERE language = 'Sanskrit' AND species_id = ANY(%s)", (ids,))
        for r in cur.fetchall():
            sanskrit[r["species_id"]] = r["local_name"]
        cur.execute("SELECT species_id, formulation FROM species_traditional_use WHERE species_id = ANY(%s) ORDER BY formulation", (ids,))
        for r in cur.fetchall():
            uses.setdefault(r["species_id"], []).append(r["formulation"])
    trees = []
    for r in rows:
        coverage = r["n_states"] / len(states)
        abundance = r["ab_sum"] / (3 * len(states))
        elev_ok = None
        clim_ok = None
        habs = hab.get(r["species_id"], [])
        if elevation is not None:
            elev_ok = any(rng and rng[0] <= elevation <= rng[1] for _, rng, _ in habs)
        if climate is not None:
            scores = [s for s in (climate_score(climate, h) for _, _, h in habs) if s is not None]
            clim_ok = max(scores) if scores else 0.0
        if elev_ok is not None and clim_ok is not None:
            fit = 100 * (0.30 * coverage + 0.20 * abundance + 0.20 * (1 if elev_ok else 0) + 0.30 * clim_ok)
        elif elev_ok is not None:
            fit = 100 * (0.45 * coverage + 0.30 * abundance + 0.25 * (1 if elev_ok else 0))
        elif clim_ok is not None:
            fit = 100 * (0.40 * coverage + 0.25 * abundance + 0.35 * clim_ok)
        else:
            fit = 100 * (0.6 * coverage + 0.4 * abundance)
        if r["introduced_only"]:
            fit *= 0.7                                  # introduced species rank below native and endemic ones
        trees.append({"id": r["species_id"], "common": r["common_name"], "sci": r["scientific_name"], "family": r["family_name"],
                      "status": r["iucn_code"], "endemic": r["is_endemic"], "height": float(r["max_height_m"]),
                      "leaf": r["leaf_type"], "states_in_region": r["n_states"], "introduced": r["introduced_only"],
                      "fit": round(fit), "elev_ok": elev_ok, "climate_ok": None if clim_ok is None else round(clim_ok, 2),
                      "habitats": [h for h, _, _ in habs], "photo": photos.get(r["species_id"]),
                      "sanskrit": sanskrit.get(r["species_id"]), "uses": uses.get(r["species_id"], [])})
    trees.sort(key=lambda t: (-t["fit"], t["common"]))
    return trees


def _valid_states(cur, raw):
    cur.execute("SELECT state_name FROM region")
    known = {r["state_name"] for r in cur.fetchall()}
    picked = []
    for s in (raw or "").split(","):
        s = s.strip()
        if s in known and s not in picked:
            picked.append(s)
    return picked[:31]


@bp.route("/api/region")
def region_api():
    """Everything the map's side panel shows for the selected states."""
    with tx() as cur:
        states = _valid_states(cur, request.args.get("states"))
        if not states:
            return jsonify({"error": "Choose at least one state."}), 400
        site = site_from_args(request.args)
        elevation, climate = site_data(site)
        trees = region_trees(cur, states, request.args, elevation, climate)
        cur.execute("""SELECT count(DISTINCT d.species_id) AS species,
                         count(DISTINCT d.species_id) FILTER (WHERE d.nativity = 'Endemic') AS endemic,
                         count(DISTINCT d.species_id) FILTER (WHERE cs.iucn_code IN ('CR','EN','VU')) AS threatened,
                         count(DISTINCT d.species_id) FILTER (WHERE d.nativity = 'Introduced') AS introduced
                       FROM species_distribution d JOIN region r ON r.region_id = d.region_id
                       JOIN species s ON s.species_id = d.species_id JOIN conservation_status cs ON cs.status_id = s.status_id
                       WHERE r.state_name = ANY(%s)""", (states,))
        totals = cur.fetchone()
        cur.execute("""SELECT f.family_name, count(DISTINCT s.species_id) AS n FROM species_distribution d
                       JOIN region r ON r.region_id = d.region_id JOIN species s ON s.species_id = d.species_id
                       JOIN plant_family f ON f.family_id = s.family_id WHERE r.state_name = ANY(%s)
                       GROUP BY f.family_name ORDER BY n DESC, f.family_name LIMIT 5""", (states,))
        families = [{"name": r["family_name"], "n": r["n"]} for r in cur.fetchall()]
        cur.execute("""SELECT h.habitat_type, h.elevation_range, count(DISTINCT sh.species_id) AS n FROM species_habitat sh
                       JOIN habitat h ON h.habitat_id = sh.habitat_id
                       JOIN species_distribution d ON d.species_id = sh.species_id JOIN region r ON r.region_id = d.region_id
                       WHERE r.state_name = ANY(%s) GROUP BY h.habitat_type, h.elevation_range
                       ORDER BY n DESC, h.habitat_type LIMIT 6""", (states,))
        habitats = []
        for r in cur.fetchall():
            rng = _elevation_range(r["elevation_range"])
            habitats.append({"name": r["habitat_type"], "n": r["n"], "range": r["elevation_range"],
                             "fits": None if elevation is None or not rng else rng[0] <= elevation <= rng[1]})
        cur.execute("""SELECT cs.iucn_code, count(DISTINCT s.species_id) AS n FROM species_distribution d
                       JOIN region r ON r.region_id = d.region_id JOIN species s ON s.species_id = d.species_id
                       JOIN conservation_status cs ON cs.status_id = s.status_id WHERE r.state_name = ANY(%s)
                       GROUP BY cs.iucn_code, cs.status_id ORDER BY cs.status_id""", (states,))
        by_status = [{"status": r["iucn_code"], "n": r["n"]} for r in cur.fetchall()]
        cur.execute("SELECT region_id FROM region WHERE state_name = ANY(%s)", (states,))
        region_ids = {r["region_id"] for r in cur.fetchall()}
    obs, ok1 = mongo.all_observations()
    sights, ok2 = mongo.all_sightings()
    in_obs = [o for o in obs if o.get("region_id") in region_ids]
    month_counts = {m: 0 for m in mongo.MONTHS}
    for g in sights:
        if g.get("region_id") in region_ids and g.get("month") in month_counts:
            month_counts[g["month"]] += 1
    site_info = None
    if site:
        site_info = {"lat": site[0], "lon": site[1], "elevation_m": None if elevation is None else round(elevation),
                     "elevation_source": "Open-Meteo (Copernicus DEM)", "climate": climate,
                     "climate_source": "Open-Meteo archive (ERA5), %d-%d mean" % CLIMATE_YEARS}
    return jsonify({"states": states, "totals": dict(totals), "families": families, "habitats": habitats,
                    "by_status": by_status, "trees": trees, "site": site_info,
                    "mongo": {"ok": ok1 and ok2, "observations": len(in_obs), "sightings": sum(month_counts.values()),
                              "sightings_by_month": list(month_counts.items())}})


@bp.route("/region.csv")
def region_csv():
    with tx() as cur:
        states = _valid_states(cur, request.args.get("states"))
        if not states:
            return render_template("error.html", code=400, message="Choose at least one state first."), 400
        site = site_from_args(request.args)
        elevation, climate = site_data(site)
        trees = region_trees(cur, states, request.args, elevation, climate)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["common_name", "scientific_name", "sanskrit_name", "family", "iucn_status", "endemic", "max_height_m", "leaf_type",
                "states_in_selection", "fit_percent", "fits_site_elevation", "ayurvedic_groups", "habitats"])
    for t in trees:
        w.writerow([_csv_safe(t["common"]), _csv_safe(t["sci"]), t["sanskrit"] or "", t["family"], t["status"],
                    "yes" if t["endemic"] else "no", t["height"], t["leaf"], t["states_in_region"], t["fit"],
                    "" if t["elev_ok"] is None else ("yes" if t["elev_ok"] else "no"), "; ".join(t["uses"]),
                    "; ".join(t.get("habitats", []))])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=vrikshadb_region_trees.csv"})


# ------------------------------------------------------------------ observations and reports
def _ids(cur):
    cur.execute("SELECT species_id FROM species")
    sp = {r["species_id"] for r in cur.fetchall()}
    cur.execute("SELECT region_id FROM region")
    rg = {r["region_id"] for r in cur.fetchall()}
    return sp, rg


@bp.route("/observe", methods=["GET", "POST"])
def observe():
    with tx() as cur:
        cur.execute("SELECT species_id, common_name, scientific_name FROM species ORDER BY common_name")
        species = cur.fetchall()
        sp_ids, rg_ids = _ids(cur)
        cur.execute("SELECT region_id, state_name FROM region ORDER BY state_name")
        regions = cur.fetchall()
    form, errors = request.form, {}
    if request.method == "POST":
        vals, errors = v.observation(form, sp_ids, rg_ids)
        if not errors:
            doc = {"species_id": vals["species_id"], "region_id": vals["region_id"], "observer": vals["observer"],
                   "date": vals["date"], "gps": vals["gps"]}
            for k in ("girth_m", "height_m"):
                if k in vals and vals[k] is not None:
                    doc[k] = vals[k]
            if vals["notes"]:
                doc["notes"] = vals["notes"]
            new_id, ok = mongo.add_observation(doc)
            if ok and new_id:
                flash(f"Thank you! Observation {new_id} was saved.", "ok")
                return redirect(url_for("public.species_detail", sid=vals["species_id"]))
            flash("The observation database is not reachable right now. Nothing was saved.", "error")
        else:
            flash("Please correct the highlighted fields. Nothing was saved.", "error")
    return render_template("observe.html", species=species, regions=regions, form=form, errors=errors,
                           today=date.today().isoformat())


@bp.route("/sighting", methods=["GET", "POST"])
def sighting():
    with tx() as cur:
        cur.execute("SELECT species_id, common_name FROM species ORDER BY common_name")
        species = cur.fetchall()
        sp_ids, rg_ids = _ids(cur)
        cur.execute("SELECT region_id, state_name FROM region ORDER BY state_name")
        regions = cur.fetchall()
    form, errors = request.form, {}
    if request.method == "POST":
        vals, errors = v.sighting(form, sp_ids, rg_ids)
        if not errors:
            new_id, ok = mongo.add_sighting(vals)
            if ok and new_id:
                flash(f"Sighting {new_id} was saved.", "ok")
                return redirect(url_for("public.species_detail", sid=vals["species_id"]))
            flash("The sightings database is not reachable right now. Nothing was saved.", "error")
        else:
            flash("Please correct the highlighted fields. Nothing was saved.", "error")
    return render_template("sighting.html", species=species, regions=regions, form=form, errors=errors,
                           months=v.MONTHS, phases=v.PHENOPHASES, intensities=v.INTENSITY, year=date.today().year)


@bp.route("/reports")
def reports():
    return render_template("reports.html")


REPORTS = {
    "species": "SELECT species_id, scientific_name, common_name, family_name, order_name, iucn_code, category_name, "
               "is_endemic, max_height_m, leaf_type FROM species_overview ORDER BY common_name",
    "richness": "SELECT r.state_name, r.biogeographic_zone, count(d.species_id) AS species, "
                "count(*) FILTER (WHERE d.nativity = 'Endemic') AS endemic FROM region r "
                "LEFT JOIN species_distribution d ON d.region_id = r.region_id "
                "GROUP BY r.region_id, r.state_name, r.biogeographic_zone ORDER BY species DESC, r.state_name",
    "threatened": "SELECT state_name, common_name, scientific_name, iucn_code FROM threatened_species_by_state "
                  "ORDER BY state_name, iucn_code, common_name",
}


def _csv_safe(value):
    """Stop spreadsheet formula injection: a text cell that starts with = + - @ is prefixed with an apostrophe."""
    if value is None:
        return ""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


@bp.route("/reports/<name>.csv")
def report_csv(name):
    if name not in REPORTS:
        return render_template("error.html", code=404, message="Report not found."), 404
    with tx() as cur:
        cur.execute(REPORTS[name])
        rows = cur.fetchall()
        cols = [d.name for d in cur.description]
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for r in rows:
        w.writerow([_csv_safe(r[c]) for c in cols])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=vrikshadb_{name}.csv"})


@bp.route("/identify")
def identify():
    return render_template("identify.html")
