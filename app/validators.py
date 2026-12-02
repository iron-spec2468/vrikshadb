"""Server-side validation: one function per form. Each returns (clean_values, errors) where errors maps field -> message."""
import re
from datetime import date, datetime

LEAF_TYPES = ["Deciduous", "Evergreen", "Evergreen conifer"]
ABUNDANCE = ["Common", "Occasional", "Rare"]
NATIVITY = ["Native", "Endemic", "Introduced"]
ZONES = ["North", "South", "East", "West", "Central", "North-East"]
LANGUAGES = ["Hindi", "Kannada", "Tamil", "Telugu", "Malayalam", "Bengali", "Marathi", "Gujarati", "Odia",
             "Assamese", "Nepali", "Sanskrit", "English"]
PARTS = ["Leaf", "Bark", "Flower", "Fruit", "Seed", "Whole tree"]
PHENOPHASES = ["Flowering", "Fruiting", "Cone maturation", "Cone shedding", "Leaf fall", "New leaves"]
INTENSITY = ["Sparse", "Moderate", "Abundant"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
INDIA_LAT, INDIA_LON = (6.0, 38.0), (68.0, 98.0)


def s(form, key):
    return (form.get(key) or "").strip()


def _int(form, key, err, field, label):
    try:
        return int(s(form, key))
    except ValueError:
        err[field] = f"Choose a valid {label}."
        return None


def _num(text, lo, hi):
    try:
        v = float(text)
    except ValueError:
        return None
    return v if lo <= v <= hi else None


def admin_login(form):
    v, e = {"email": s(form, "email").lower(), "password": form.get("password") or ""}, {}
    if not v["email"] or len(v["email"]) > 60:
        e["email"] = "Enter your e-mail address."
    if not v["password"] or len(v["password"]) > 100:
        e["password"] = "Enter your password."
    return v, e


def species(form, family_ids, status_ids):
    v, e = {}, {}
    v["scientific_name"] = s(form, "scientific_name")
    if len(v["scientific_name"]) > 60 or not re.fullmatch(r"[A-Z][a-z]+ [a-z-]+", v["scientific_name"]):
        e["scientific_name"] = "Enter the scientific name as Genus species, e.g. Tectona grandis."
    v["common_name"] = s(form, "common_name")
    if not 2 <= len(v["common_name"]) <= 40 or not re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", v["common_name"]):
        e["common_name"] = "Common name: 2 to 40 letters."
    h = _num(s(form, "max_height_m"), 0.1, 120)
    if h is None:
        e["max_height_m"] = "Maximum height must be between 0.1 and 120 m."
    v["max_height_m"] = h
    v["leaf_type"] = s(form, "leaf_type")
    if v["leaf_type"] not in LEAF_TYPES:
        e["leaf_type"] = "Choose a leaf type from the list."
    v["flowering_season"] = s(form, "flowering_season") or None
    if v["flowering_season"] and len(v["flowering_season"]) > 25:
        e["flowering_season"] = "Flowering season: at most 25 characters."
    v["is_endemic"] = form.get("is_endemic") == "on"
    v["ecological_importance"] = s(form, "ecological_importance") or None
    if v["ecological_importance"] and len(v["ecological_importance"]) > 500:
        e["ecological_importance"] = "At most 500 characters."
    v["family_id"] = _int(form, "family_id", e, "family_id", "family")
    if v["family_id"] is not None and v["family_id"] not in family_ids:
        e["family_id"] = "Choose an existing plant family."
    v["status_id"] = _int(form, "status_id", e, "status_id", "status")
    if v["status_id"] is not None and v["status_id"] not in status_ids:
        e["status_id"] = "Choose an existing conservation status."
    return v, e


def family(form):
    v, e = {"family_name": s(form, "family_name"), "order_name": s(form, "order_name"),
            "description": s(form, "description") or None}, {}
    if not re.fullmatch(r"[A-Z][a-z]+aceae", v["family_name"]) or len(v["family_name"]) > 40:
        e["family_name"] = "A family name is one word ending in -aceae, e.g. Fabaceae."
    if not re.fullmatch(r"[A-Z][a-z]+ales", v["order_name"]) or len(v["order_name"]) > 40:
        e["order_name"] = "An order name is one word ending in -ales, e.g. Fabales."
    if v["description"] and len(v["description"]) > 300:
        e["description"] = "At most 300 characters."
    return v, e


def habitat(form):
    v, e = {"habitat_type": s(form, "habitat_type"), "climate": s(form, "climate") or None}, {}
    if not 3 <= len(v["habitat_type"]) <= 50:
        e["habitat_type"] = "Habitat type: 3 to 50 characters."
    if v["climate"] and len(v["climate"]) > 40:
        e["climate"] = "Climate: at most 40 characters."
    lo, hi = _num(s(form, "elev_min"), 0, 8000), _num(s(form, "elev_max"), 0, 8000)
    if lo is None or hi is None or lo >= hi:
        e["elev_min"] = "Enter a minimum below the maximum elevation (0 to 8000 m)."
        v["elevation_range"] = None
    else:
        v["elevation_range"] = f"{int(lo)}-{int(hi)} m"
    return v, e


def region(form):
    v, e = {"state_name": s(form, "state_name"), "geographic_zone": s(form, "geographic_zone"),
            "biogeographic_zone": s(form, "biogeographic_zone")}, {}
    if not re.fullmatch(r"[A-Za-z][A-Za-z ]{1,29}", v["state_name"]):
        e["state_name"] = "State name: letters and spaces only."
    if v["geographic_zone"] not in ZONES:
        e["geographic_zone"] = "Choose a geographic zone from the list."
    if not re.fullmatch(r"[A-Za-z][A-Za-z -]{1,24}", v["biogeographic_zone"]):
        e["biogeographic_zone"] = "Biogeographic zone: letters only, at most 25."
    return v, e


def distribution(form, region_ids):
    v, e = {"abundance": s(form, "abundance"), "nativity": s(form, "nativity")}, {}
    v["region_id"] = _int(form, "region_id", e, "region_id", "state")
    if v["region_id"] is not None and v["region_id"] not in region_ids:
        e["region_id"] = "Choose an existing state."
    if v["abundance"] not in ABUNDANCE:
        e["abundance"] = "Choose Common, Occasional or Rare."
    if v["nativity"] not in NATIVITY:
        e["nativity"] = "Choose Native, Endemic or Introduced."
    return v, e


def habitat_link(form, habitat_ids):
    v, e = {}, {}
    v["habitat_id"] = _int(form, "habitat_id", e, "habitat_id", "habitat")
    if v["habitat_id"] is not None and v["habitat_id"] not in habitat_ids:
        e["habitat_id"] = "Choose an existing habitat."
    return v, e


def local_name(form):
    v, e = {"local_name": s(form, "local_name"), "language": s(form, "language")}, {}
    if not 1 <= len(v["local_name"]) <= 40:
        e["local_name"] = "Local name: 1 to 40 characters."
    if v["language"] not in LANGUAGES:
        e["language"] = "Choose a language from the list."
    return v, e


def image_part(form):
    v, e = {"plant_part": s(form, "plant_part")}, {}
    if v["plant_part"] not in PARTS:
        e["plant_part"] = "Choose a plant part from the list."
    return v, e


def observation(form, species_ids, region_ids):
    v, e = {}, {}
    v["species_id"] = _int(form, "species_id", e, "species_id", "species")
    if v["species_id"] is not None and v["species_id"] not in species_ids:
        e["species_id"] = "That species is not in the database."
    v["region_id"] = _int(form, "region_id", e, "region_id", "state")
    if v["region_id"] is not None and v["region_id"] not in region_ids:
        e["region_id"] = "That state is not in the database."
    v["observer"] = s(form, "observer")
    if not 2 <= len(v["observer"]) <= 60 or not re.fullmatch(r"[A-Za-z][A-Za-z .'-]*", v["observer"]):
        e["observer"] = "Observer name: 2 to 60 letters."
    v["date"] = s(form, "date")
    try:
        d = datetime.strptime(v["date"], "%Y-%m-%d").date()
        if d > date.today():
            e["date"] = "The date cannot be in the future."
    except ValueError:
        e["date"] = "Enter the date as YYYY-MM-DD."
    lat, lon = _num(s(form, "lat"), *INDIA_LAT), _num(s(form, "lon"), *INDIA_LON)
    if lat is None:
        e["lat"] = "Latitude must be inside India (6 to 38)."
    if lon is None:
        e["lon"] = "Longitude must be inside India (68 to 98)."
    v["gps"] = [lat, lon]
    for key, lo, hi, label in (("girth_m", 0.01, 30, "Girth 0.01 to 30 m"), ("height_m", 0.1, 120, "Height 0.1 to 120 m")):
        raw = s(form, key)
        if raw:
            n = _num(raw, lo, hi)
            if n is None:
                e[key] = label + "."
            v[key] = n
    v["notes"] = s(form, "notes")
    if len(v["notes"]) > 500:
        e["notes"] = "Notes: at most 500 characters."
    return v, e


def sighting(form, species_ids, region_ids):
    v, e = {}, {}
    v["species_id"] = _int(form, "species_id", e, "species_id", "species")
    if v["species_id"] is not None and v["species_id"] not in species_ids:
        e["species_id"] = "That species is not in the database."
    v["region_id"] = _int(form, "region_id", e, "region_id", "state")
    if v["region_id"] is not None and v["region_id"] not in region_ids:
        e["region_id"] = "That state is not in the database."
    v["year"] = _int(form, "year", e, "year", "year")
    if v["year"] is not None and not 1900 <= v["year"] <= date.today().year:
        e["year"] = "Year must be between 1900 and this year."
    v["month"] = s(form, "month")
    if v["month"] not in MONTHS:
        e["month"] = "Choose a month."
    v["phenophase"] = s(form, "phenophase")
    if v["phenophase"] not in PHENOPHASES:
        e["phenophase"] = "Choose a phase from the list."
    v["intensity"] = s(form, "intensity")
    if v["intensity"] not in INTENSITY:
        e["intensity"] = "Choose Sparse, Moderate or Abundant."
    return v, e
