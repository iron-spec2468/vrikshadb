"""Data-quality page and Sources page: what the database knows, where it came from and where the gaps are."""
import json
from pathlib import Path

from flask import Blueprint, render_template

from . import mongo
from .db import tx

bp = Blueprint("quality", __name__)
ROOT = Path(__file__).resolve().parent.parent


def _cache(name):
    p = ROOT / "scripts" / name
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


@bp.route("/quality")
def quality():
    iucn_cache, photo_cache = _cache("iucn_status_cache.json"), _cache("photo_cache.json")
    with tx() as cur:
        cur.execute("""SELECT s.species_id, s.scientific_name, s.common_name, cs.iucn_code, f.family_name,
                              p.added_from, p.iucn_source, (ph.species_id IS NOT NULL) AS has_photo
                       FROM species s JOIN conservation_status cs ON cs.status_id = s.status_id
                       JOIN plant_family f ON f.family_id = s.family_id
                       LEFT JOIN species_provenance p ON p.species_id = s.species_id
                       LEFT JOIN species_photo ph ON ph.species_id = s.species_id ORDER BY s.common_name""")
        rows = cur.fetchall()
        cur.execute("SELECT species_id, count(*) AS n FROM species_distribution GROUP BY species_id")
        n_states = {r["species_id"]: r["n"] for r in cur.fetchall()}
        cur.execute("SELECT added_from, count(*) AS n FROM species_provenance GROUP BY added_from ORDER BY n DESC")
        groups_raw = cur.fetchall()
    obs, mongo_ok = mongo.all_observations()
    seen = {o.get("species_id") for o in obs}

    total = len(rows)
    with_photo = [r for r in rows if r["has_photo"]]
    no_photo = []
    for r in rows:
        if not r["has_photo"]:
            status = (photo_cache.get(r["scientific_name"]) or {}).get("status", "not looked up")
            no_photo.append(dict(r, reason=status if status != "ok" else "the photo file is shared with another species"))
    ne = [r for r in rows if r["iucn_code"] == "NE"]
    dd = [r for r in rows if r["iucn_code"] == "DD"]
    differs = []
    for r in rows:
        ext = (iucn_cache.get(r["scientific_name"]) or {}).get("codes")
        if ext and r["iucn_code"] not in ext and r["added_from"] == "Original sample":
            differs.append(dict(r, external=", ".join(ext)))
    not_seen = [r for r in rows if r["species_id"] not in seen]
    single_state = [r for r in rows if n_states.get(r["species_id"], 0) <= 1]
    groups = []
    for g in groups_raw:
        members = [r for r in rows if r["added_from"] == g["added_from"]]
        groups.append({"name": g["added_from"], "n": g["n"], "photos": sum(1 for r in members if r["has_photo"]),
                       "ne": sum(1 for r in members if r["iucn_code"] == "NE")})
    iucn_sources = {}
    for r in rows:
        iucn_sources[r["iucn_source"] or "unknown"] = iucn_sources.get(r["iucn_source"] or "unknown", 0) + 1
    return render_template("quality.html", total=total, n_photo=len(with_photo), no_photo=no_photo, ne=ne, dd=dd, differs=differs,
                           not_seen=not_seen, single_state=single_state, groups=groups, iucn_sources=iucn_sources, mongo_ok=mongo_ok)


BOOKS = [
    ("Ayurvedic tree groups", "Dashamoola (Brihat Panchamula), Triphala and Panchavalkala as described in the classical Charaka Samhita and "
                              "Sushruta Samhita, and the drug lists of the Ayurvedic materia medica.",
     "Ayurvedic Pharmacopoeia of India (Government of India, Ministry of AYUSH); Kirtikar and Basu, Indian Medicinal Plants"),
    ("Himalayan flora", "Trees of the Himalaya and the north-east.",
     "Champion and Seth (1968), A Revised Survey of the Forest Types of India; Polunin and Stainton, Flowers of the Himalaya"),
    ("Western Ghats flora", "Trees and endemics of the Western Ghats.",
     "Gamble, Flora of the Presidency of Madras; Ramesh and Pascal (1997), Atlas of Endemics of the Western Ghats"),
    ("Mangrove and coastal flora", "Mangroves and coastal trees.",
     "Naskar and Mandal (1999), Ecology and Biodiversity of Indian Mangroves; Champion and Seth (1968)"),
    ("Arid-zone flora", "Trees of the Thar and the dry north-west.", "Bhandari (1978), Flora of the Indian Desert; Champion and Seth (1968)"),
    ("Temple and avenue trees", "Commonly planted native and introduced trees.", "Brandis (1906), Indian Trees; local nursery or city tree lists"),
    ("Compiled sample", "Well-known Indian trees compiled for the sample database.", "Gamble, Flora of the Presidency of Madras; Brandis, Indian Trees (1906)"),
    ("Original sample", "The 19 species of the first sample set.", "iucnredlist.org"),
]


@bp.route("/sources")
def sources():
    with tx() as cur:
        cur.execute("SELECT added_from, count(*) AS n FROM species_provenance GROUP BY added_from")
        counts = {r["added_from"]: r["n"] for r in cur.fetchall()}
        cur.execute("SELECT count(*) AS n FROM species")
        total = cur.fetchone()["n"]
        cur.execute("SELECT count(*) AS n FROM species_photo")
        photos = cur.fetchone()["n"]
    books = [dict(group=g, what=w, books=b, n=counts.get(g, 0)) for g, w, b in BOOKS]
    return render_template("sources.html", books=books, total=total, photos=photos)
