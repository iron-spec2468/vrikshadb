<div align="center">

# 🌳 VrikshaDB

### A relational database and web portal for Indian tree species, biodiversity and conservation

Search 223 tree species, compare them, and **draw a plot on a map to get a ranked list of native trees that suit it** — with elevation, climate and a printable planting plan.

![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-field%20data-47A248?logo=mongodb&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-map-199900?logo=leaflet&logoColor=white)
![Tests](https://img.shields.io/badge/tests-55%20passing-brightgreen)

**Project link:** https://github.com/iron-spec2468/vrikshadb

**Run locally:** after setup, start the portal with `python run.py` and open **http://127.0.0.1:5000** (also reachable as http://localhost:5000)

</div>

---

## ✨ Highlights

| | |
|---|---|
| 🔎 **Search and filter** | By scientific, common, local or Sanskrit name; by family, state, habitat, IUCN status, endemic flag and leaf type; card or table view |
| 🗺️ **Plot-based planner** | Click states or draw your own plot anywhere in India; trees are ranked by coverage, abundance, **site elevation and climate** (Open-Meteo); shareable `#p=` link |
| 📄 **Planting plan (PDF)** | One click builds a printable report for the selected plot, with Sanskrit names, Ayurvedic groups, matches and cautions |
| 🌿 **Photos with credit** | 197 species have an openly licensed photograph; photographer and licence are stored and shown |
| 🪔 **Traditional use** | Dashamoola, Triphala, Panchavalkala and single-drug records with the classical text they come from |
| 🧪 **Honest data** | Every species records where it came from and which books to verify it with; a data-quality page lists the gaps |
| 🛡️ **Secure by design** | Least-privilege database roles, bcrypt checked inside PostgreSQL, CSRF tokens, CSP headers, three layers of validation, audit trail |

## 🧱 Tech stack

| Layer | Technology |
|---|---|
| Relational database | PostgreSQL 16 — 13 tables in 3NF, 3 views, a stored procedure, audit triggers, roles |
| Document database | MongoDB — field observations and seasonal sightings with `$jsonSchema` validators |
| Back end | Python, Flask, psycopg 3, PyMongo, Pillow, ReportLab |
| Front end | HTML, CSS, JavaScript, Leaflet (Esri, Topo, Satellite and OSM layers) |
| External data | Open-Meteo (elevation and ERA5 climate), Wikimedia Commons (photographs), Wikidata and GBIF (IUCN look-up) |

Every page labels where its data comes from: **PostgreSQL**, **MongoDB**, or **Flask** (calculated by the app).

## 🗂️ Data model

```mermaid
erDiagram
    PLANT_FAMILY ||--o{ SPECIES : "has"
    CONSERVATION_STATUS ||--o{ SPECIES : "rates"
    ADMIN |o--o{ SPECIES : "manages"
    ADMIN |o--o{ AUDIT_LOG : "performs"
    SPECIES ||--o{ SPECIES_LOCAL_NAME : "known as"
    SPECIES ||--o{ SPECIES_IMAGE : "pictured by"
    SPECIES ||--o{ SPECIES_TRADITIONAL_USE : "used as"
    SPECIES ||--|| SPECIES_PROVENANCE : "sourced from"
    SPECIES ||--o{ SPECIES_DISTRIBUTION : "occurs in"
    REGION ||--o{ SPECIES_DISTRIBUTION : "hosts"
    SPECIES ||--o{ SPECIES_HABITAT : "grows in"
    HABITAT ||--o{ SPECIES_HABITAT : "supports"
```

MongoDB holds `field_observations` and `seasonal_sightings`; each document carries the `species_id` and `region_id` of its PostgreSQL record, checked before saving.

## 📊 The data

**223 species** · 63 families · 31 states and territories · 18 forest types with climate ranges · 950 species–state records · 395 local and Sanskrit names · 245 image records · 73 traditional-use records · 39 field observations · 40 seasonal sightings.

- **Sources:** Ayurvedic tree groups and drug lists; Himalayan, Western Ghats, mangrove and coastal, and arid-zone floras; temple and avenue trees; a compiled sample of well-known trees. The species lists were compiled from general knowledge of these floras; the books named for each group (for example Champion and Seth 1968, Gamble, Brandis, the Ayurvedic Pharmacopoeia of India) are the ones to **verify against** — the provenance table does not claim a page was consulted.
- **Photographs:** found by `scripts/fetch_photos.py` from Wikipedia / Wikidata on Wikimedia Commons. Only CC BY, CC BY-SA, CC0 and public-domain files are used.
- **IUCN categories** of added species were looked up in Wikidata and GBIF (`scripts/verify_iucn.py`); species with no result show **NE**. Please verify statuses on iucnredlist.org before citing them.
- **Climate ranges** per forest type are approximate classes, not measurements.
- **Map outlines** (`app/static/data/india_states.geojson`) come from a public GitHub gist (licence not stated); they are for display only and are not an authoritative boundary.
- **Idea credit:** the plot-drawing workflow and link format follow the open-source project [Replantio](https://github.com/gdavidss/replantio) (MIT). No Replantio code or data is used.

## 🖥️ What the portal does

- **Species pages** merge PostgreSQL data with MongoDB observations and sightings; compare two or three species side by side.
- **Region map:** states shaded by species recorded, threatened species or endemic records. Click a state (shift-click for several) or draw a plot; the panel shows area, centre, states under the plot, site elevation, mean rainfall and temperature, field observations inside the plot, and the ranked trees with filters.
- **Fit score:** coverage, abundance, elevation match and climate match combined into a 0–100 score; trees that are only introduced in the area are down-weighted (× 0.7).
- **Planting plan:** `/plan.pdf` for the selected plot or states.
- **Dashboard, reports, forms:** SQL aggregates and a MongoDB pipeline; CSV downloads; observation and sighting forms validated against PostgreSQL.
- **Data quality and Sources:** `/quality` and `/sources`.
- **Administrators:** add, edit and delete species (through `sp_add_species`), link states, habitats, names and images, manage reference data, and read the audit log written by database triggers.

## 🚀 Getting started (Windows, no Docker)

1. **Install the databases** (once; each asks Windows for administrator permission):
   ```
   winget install PostgreSQL.PostgreSQL.16
   winget install MongoDB.Server
   ```
2. **Install Python packages** (Python 3.10+):
   ```
   pip install -r requirements.txt
   ```
3. **Configure:** copy `.env.example` to `.env` and put your PostgreSQL password into `PG_ADMIN_DSN`. Change `SECRET_KEY` and the other values.
4. **Build the databases** (schema, sample data, security, MongoDB collections):
   ```
   python scripts/setup_db.py          # add --reset to drop and rebuild everything
   ```
   The two demo administrators (`admin.one@vrikshadb.org`, `admin.two@vrikshadb.org`) use the password from `DEMO_ADMIN_PASSWORD` in `.env`; the other administrators in the sample data have placeholder hashes and cannot sign in.
5. **Run the portal:**
   ```
   python run.py
   ```
   Open http://127.0.0.1:5000. The map needs an Internet connection.

## ✅ Tests

```
python tests/test_db.py     # 21 database tests (sql/tests.sql)
python tests/test_app.py    # 34 portal tests
```

The tests start their own temporary PostgreSQL (`pixeltable-pgserver`) and an in-memory MongoDB (`mongomock`). That embedded PostgreSQL has no `pgcrypto`, so `tests/pgcrypto_shim.sql` stands in for it in tests; `sql/tests.sql` also passes on a normal PostgreSQL 16 install.

## 📁 Repository layout

```
app/       Flask portal: routes, validators, database and MongoDB access, templates, static files, map
scripts/   setup_db.py, build_extra_data.py, extra_data.py, verify_iucn.py, fetch_photos.py (+ caches)
sql/       schema.sql, data.sql, data_extra.sql, security.sql, queries.sql, tests.sql, mongo_seed*.json
tests/     test_db.py, test_app.py, harness.py, pgcrypto_shim.sql
```

## 🔐 Security notes

The Flask login `vk_web` has no rights of its own; each request switches to `vk_public` or `vk_admin` with `SET LOCAL ROLE`. Passwords are bcrypt hashes checked inside the database by `vk_admin_login`. SQL is parameterised, output is escaped, uploads are checked, sign-in is throttled and every admin change is audited. Sample `password_hash` values are placeholders, not real credentials.

## 🗺️ Status

| Area | Status |
|---|---|
| PostgreSQL schema, data, security, 12 sample queries | Done — 21 tests pass |
| Flask portal, map planner, planting-plan PDF, photos, quality and sources pages, admin, observations | Done — 34 tests pass |
| Leaf-image identification (CNN) | Not built yet |
| Admin forms for traditional-use, provenance and photo data | Not built; loaded from `data_extra.sql` and shown read-only |
| Species-specific climate tolerances | Not available; the fit uses approximate forest-type ranges |
