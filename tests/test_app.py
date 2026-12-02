"""End-to-end tests of the Flask portal (Flask test client) against an embedded PostgreSQL + mongomock.
    python tests/test_app.py"""
import io
import re
import sys
import unittest
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402
from app import create_app  # noqa: E402

ADMIN_EMAIL = "admin.one@vrikshadb.org"


class PortalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = harness.Env()
        cls.app = create_app(cls.env.app_config())
        import app.public as pub
        cls._real_climate = pub.fetch_climate
        pub.fetch_climate = lambda lat, lon: None

    @classmethod
    def tearDownClass(cls):
        import app.public as pub
        pub.fetch_climate = cls._real_climate
        cls.env.stop()

    # ---------------------------------------------------------------- helpers
    def client(self):
        c = self.app.test_client()
        with c.session_transaction() as s:
            s["csrf"] = "tok"
        return c

    def post(self, c, url, data=None, **kw):
        d = dict(data or {})
        d.setdefault("csrf_token", "tok")
        return c.post(url, data=d, **kw)

    def login(self, c=None):
        c = c or self.client()
        r = self.post(c, "/login", {"email": ADMIN_EMAIL, "password": harness.DEMO_PASSWORD})
        self.assertEqual(r.status_code, 302, r.get_data(as_text=True)[:300])
        with c.session_transaction() as s:
            s["csrf"] = "tok"
        return c

    def sql(self, query, params=()):
        with psycopg.connect(self.env.super_dsn) as conn:
            return conn.execute(query, params or None).fetchall()      # no params: a literal % in LIKE is not a placeholder

    def species_form(self, **over):
        d = {"scientific_name": "Ficus auriculata", "common_name": "Roxburgh fig", "max_height_m": "30", "leaf_type": "Deciduous",
             "flowering_season": "Feb-Apr", "family_id": "15", "status_id": "7", "ecological_importance": "Sacred fig; wildlife food"}
        d.update(over)
        return d

    # ---------------------------------------------------------------- public pages
    def test_01_home_and_pages_render(self):
        c = self.client()
        for url in ("/", "/species", "/compare", "/dashboard", "/map", "/observe", "/sighting", "/reports", "/identify", "/login"):
            r = c.get(url)
            self.assertEqual(r.status_code, 200, url)
        html = c.get("/").get_data(as_text=True)
        self.assertIn("223", html)
        self.assertEqual(c.get("/nope").status_code, 404)
        self.assertEqual(c.get("/species/9999").status_code, 404)

    def test_02_search_and_filters(self):
        c = self.client()
        self.assertIn("223 species in the database", c.get("/species").get_data(as_text=True))
        self.assertIn("Neem", c.get("/species?q=Bevu").get_data(as_text=True))          # local name search
        self.assertIn("Teak", c.get("/species?q=tectona").get_data(as_text=True))       # case-insensitive scientific name
        n_palm = self.sql("""SELECT count(*) FROM species s WHERE s.common_name ILIKE '%palm%' OR s.scientific_name ILIKE '%palm%'
                             OR EXISTS (SELECT 1 FROM species_local_name n WHERE n.species_id = s.species_id AND n.local_name ILIKE '%palm%')""")[0][0]
        self.assertGreaterEqual(n_palm, 3)
        self.assertIn(f"{n_palm} species match", c.get("/species?q=palm").get_data(as_text=True))
        self.assertIn("0 species match", c.get("/species?q=resin").get_data(as_text=True))    # descriptions are not searched, only names
        want = [r[0] for r in self.sql("""SELECT o.common_name FROM species_overview o WHERE o.iucn_code = 'EN'
              AND EXISTS (SELECT 1 FROM species_distribution d JOIN region r USING (region_id) WHERE d.species_id = o.species_id AND r.state_name = 'Karnataka')
              AND EXISTS (SELECT 1 FROM species_habitat sh JOIN habitat h USING (habitat_id) WHERE sh.species_id = o.species_id AND h.habitat_type = 'Tropical Wet Evergreen Forest')""")]
        self.assertIn("Indian Gurjan", want)
        flag = c.get("/species?state=Karnataka&habitat=Tropical+Wet+Evergreen+Forest&status=EN").get_data(as_text=True)
        self.assertIn(f"{len(want)} species match", flag)
        for name in want:
            self.assertIn(name, flag)
        n_end = self.sql("SELECT count(*) FROM species WHERE is_endemic")[0][0]
        self.assertGreaterEqual(n_end, 11)
        self.assertIn(f"{n_end} species match", c.get("/species?endemic=yes").get_data(as_text=True))
        # an unknown filter value is ignored instead of breaking the query
        self.assertIn("223 species in the database", c.get("/species?family=%27%3B+DROP+TABLE+species%3B--").get_data(as_text=True))
        self.assertIn("0 species match", c.get("/species?q=%27+OR+%271%27%3D%271").get_data(as_text=True))
        self.assertEqual(self.sql("SELECT count(*) FROM species")[0][0], 223)             # nothing was dropped

    def test_02b_sort_and_view(self):
        c = self.client()
        by_status = c.get("/species?sort=status&view=table").get_data(as_text=True)
        first = self.sql("SELECT common_name FROM species_overview o ORDER BY CASE o.iucn_code WHEN 'CR' THEN 1 WHEN 'EN' THEN 2 ELSE 9 END, o.common_name LIMIT 1")[0][0]
        self.assertLess(by_status.index(first), by_status.index("Banyan"))
        self.assertIn("<table", c.get("/species?view=table").get_data(as_text=True))
        self.assertIn("spcard", c.get("/species?view=cards").get_data(as_text=True))
        self.assertEqual(c.get("/species?sort=name;DROP").status_code, 200)               # a bad sort falls back to the default

    def test_03_species_page_merges_postgres_and_mongo(self):
        html = self.client().get("/species/8").get_data(as_text=True)
        self.assertIn("White Dammar", html)
        self.assertIn("Critically Endangered", html)
        self.assertIn("Dhupa", html)                  # local name (PostgreSQL)
        self.assertIn("OBS006", html)                 # field observation (MongoDB)
        self.assertIn("Meera Iyer", html)

    def test_04_compare(self):
        html = self.client().get("/compare?id=1&id=4&id=8").get_data(as_text=True)
        for name in ("Teak", "Neem", "White Dammar", "Lamiaceae", "Meliaceae"):
            self.assertIn(name, html)
        self.assertIn("Choose two or three", self.client().get("/compare?id=1").get_data(as_text=True))

    def test_05_dashboard_map_and_reports(self):
        c = self.client()
        d = c.get("/dashboard").get_data(as_text=True)
        self.assertIn("Sightings per month", d)
        self.assertIn("Karnataka", d)
        m = c.get("/api/map.json").get_json()
        self.assertEqual(len(m["states"]), 31)
        self.assertEqual(len(m["observations"]), 39)
        self.assertIn("leaflet", c.get("/map").get_data(as_text=True).lower())
        lines = c.get("/reports/species.csv").get_data(as_text=True).strip().splitlines()
        self.assertEqual(len(lines), 224)
        self.assertEqual(len(c.get("/reports/threatened.csv").get_data(as_text=True).strip().splitlines()),
                         self.sql("SELECT count(*) FROM threatened_species_by_state")[0][0] + 1)
        self.assertEqual(c.get("/reports/nothing.csv").status_code, 404)

    # ---------------------------------------------------------------- security
    def test_06_security_headers_and_cookie(self):
        r = self.client().get("/")
        h = r.headers
        self.assertIn("default-src 'self'", h["Content-Security-Policy"])
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["Referrer-Policy"], "strict-origin-when-cross-origin")   # tile servers need a Referer
        c = self.client()
        r = self.post(c, "/login", {"email": ADMIN_EMAIL, "password": harness.DEMO_PASSWORD})
        cookie = r.headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_07_csrf_is_required(self):
        c = self.client()
        self.assertEqual(c.post("/login", data={"email": ADMIN_EMAIL, "password": "x"}).status_code, 400)
        self.assertEqual(c.post("/login", data={"email": ADMIN_EMAIL, "password": "x", "csrf_token": "wrong"}).status_code, 400)
        self.assertEqual(c.post("/observe", data={"species_id": "1"}).status_code, 400)

    def test_08_admin_pages_need_sign_in(self):
        c = self.client()
        for url in ("/admin", "/admin/species", "/admin/species/new", "/admin/audit", "/admin/reference"):
            r = c.get(url)
            self.assertEqual(r.status_code, 302, url)
            self.assertIn("/login", r.headers["Location"])
        r = self.post(c, "/admin/species/new", self.species_form())
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.sql("SELECT count(*) FROM species WHERE scientific_name = 'Ficus auriculata'")[0][0], 0)

    def test_09_login_messages_are_generic_and_lockout_works(self):
        c = self.client()
        wrong = self.post(c, "/login", {"email": ADMIN_EMAIL, "password": "not-the-password"}).get_data(as_text=True)
        unknown = self.post(c, "/login", {"email": "nobody@vrikshadb.org", "password": "not-the-password"}).get_data(as_text=True)
        self.assertIn("Invalid e-mail or password.", wrong)
        self.assertIn("Invalid e-mail or password.", unknown)
        # an account whose stored hash is only a placeholder can never sign in
        self.assertIn("Invalid e-mail or password.", self.post(c, "/login", {"email": "ananya.rao@vrikshadb.org", "password": "x"}).get_data(as_text=True))
        victim = {"email": "lockme@vrikshadb.org", "password": "bad"}
        codes = [self.post(c, "/login", victim).status_code for _ in range(6)]
        self.assertEqual(codes[:5], [200] * 5)
        self.assertEqual(codes[5], 429)

    def test_10_sign_in_and_out(self):
        c = self.login()
        self.assertIn("Admin One", c.get("/admin").get_data(as_text=True))
        r = self.post(c, "/logout")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(c.get("/admin").status_code, 302)
        # a next= pointing to another site is ignored
        c2 = self.client()
        r = self.post(c2, "/login?next=//evil.example", {"email": ADMIN_EMAIL, "password": harness.DEMO_PASSWORD})
        self.assertTrue(r.headers["Location"].endswith("/admin"))

    # ---------------------------------------------------------------- admin flows and the audit trail
    def test_11_add_species_validation_and_audit(self):
        c = self.login()
        empty = self.post(c, "/admin/species/new", {}).get_data(as_text=True)
        self.assertGreaterEqual(empty.count('class="err"'), 5)                  # all errors shown at once
        self.assertEqual(self.sql("SELECT count(*) FROM species")[0][0], 223)
        r = self.post(c, "/admin/species/new", self.species_form(scientific_name="tectona"))
        self.assertIn("Genus species", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/new", self.species_form(max_height_m="500"))
        self.assertIn("between 0.1 and 120", r.get_data(as_text=True))
        before = self.sql("SELECT coalesce(max(log_id), 0) FROM audit_log")[0][0]
        r = self.post(c, "/admin/species/new", self.species_form())
        self.assertEqual(r.status_code, 302)
        sid = int(re.search(r"/admin/species/(\d+)/edit", r.headers["Location"]).group(1))
        rows = self.sql("SELECT admin_id, table_name, action FROM audit_log WHERE log_id > %s", (before,))
        self.assertEqual(rows, [(1, "species", "INSERT")])
        # duplicate scientific name: plain message, nothing added
        r = self.post(c, "/admin/species/new", self.species_form())
        self.assertIn("already exists", r.get_data(as_text=True))
        self.assertEqual(self.sql("SELECT count(*) FROM species WHERE scientific_name = 'Ficus auriculata'")[0][0], 1)
        # edit, then delete
        r = self.post(c, f"/admin/species/{sid}/edit", self.species_form(status_id="4", common_name="Sacred fig"), follow_redirects=True)
        self.assertIn("Species updated", r.get_data(as_text=True))
        self.assertEqual(self.sql("SELECT status_id FROM species WHERE species_id = %s", (sid,))[0][0], 4)
        self.assertIn("Delete Sacred fig", c.get(f"/admin/species/{sid}/delete").get_data(as_text=True))
        r = self.post(c, f"/admin/species/{sid}/delete")
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.sql("SELECT count(*) FROM species WHERE species_id = %s", (sid,))[0][0], 0)
        actions = [a for (a,) in self.sql("SELECT action FROM audit_log WHERE log_id > %s AND table_name = 'species' ORDER BY log_id", (before,))]
        self.assertEqual(actions, ["INSERT", "UPDATE", "DELETE"])
        self.assertIn("INSERT", c.get("/admin/audit?table=species&action=INSERT").get_data(as_text=True))

    def test_12_linked_records(self):
        c = self.login()
        r = self.post(c, "/admin/species/10/localname", {"local_name": "Amba", "language": "Marathi"}, follow_redirects=True)
        self.assertIn("Local name added", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/10/localname", {"local_name": "Amba", "language": "Marathi"}, follow_redirects=True)
        self.assertIn("already recorded", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/10/distribution", {"region_id": "1", "abundance": "Rare", "nativity": "Native"}, follow_redirects=True)
        self.assertIn("Distribution added", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/10/distribution", {"region_id": "1", "abundance": "Rare", "nativity": "Native"}, follow_redirects=True)
        self.assertIn("already linked", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/10/habitat", {"habitat_id": "1"}, follow_redirects=True)
        self.assertIn("Habitat linked", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/10/habitat/1/delete", follow_redirects=True)
        self.assertIn("Habitat unlinked", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/10/distribution/1/delete", follow_redirects=True)
        self.assertIn("Distribution removed", r.get_data(as_text=True))
        r = self.post(c, "/admin/species/10/localname/delete", {"local_name": "Amba"}, follow_redirects=True)
        self.assertIn("Local name removed", r.get_data(as_text=True))

    def test_13_reference_data(self):
        c = self.login()
        r = self.post(c, "/admin/family/new", {"family_name": "Hamamelidaceae", "order_name": "Saxifragales"}, follow_redirects=True)
        self.assertIn("Plant family added", r.get_data(as_text=True))
        r = self.post(c, "/admin/family/new", {"family_name": "Hamamelidaceae", "order_name": "Saxifragales"}, follow_redirects=True)
        self.assertIn("already in the database", r.get_data(as_text=True))
        r = self.post(c, "/admin/family/new", {"family_name": "oak", "order_name": "x"})
        self.assertIn("ending in -aceae", r.get_data(as_text=True))
        r = self.post(c, "/admin/habitat/new", {"habitat_type": "Alpine Meadow", "climate": "Cold", "elev_min": "3500", "elev_max": "4500"}, follow_redirects=True)
        self.assertIn("Habitat added", r.get_data(as_text=True))
        r = self.post(c, "/admin/habitat/new", {"habitat_type": "Bad Range", "elev_min": "900", "elev_max": "100"})
        self.assertIn("minimum below the maximum", r.get_data(as_text=True))
        r = self.post(c, "/admin/region/new", {"state_name": "Ladakh", "geographic_zone": "North", "biogeographic_zone": "Himalaya"}, follow_redirects=True)
        self.assertIn("State added", r.get_data(as_text=True))

    def test_14_image_upload_is_checked(self):
        c = self.login()
        fake = io.BytesIO(b"MZ\x90\x00 this is not an image")
        r = self.post(c, "/admin/species/3/image", {"plant_part": "Leaf", "photo": (fake, "evil.jpg")},
                      content_type="multipart/form-data", follow_redirects=True)
        self.assertIn("Only JPG or PNG", r.get_data(as_text=True))
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (40, 30), (30, 120, 60)).save(buf, "PNG")
        buf.seek(0)
        r = self.post(c, "/admin/species/3/image", {"plant_part": "Fruit", "photo": (buf, "leaf.png")},
                      content_type="multipart/form-data", follow_redirects=True)
        self.assertIn("Image added", r.get_data(as_text=True))
        url = self.sql("SELECT image_url FROM species_image WHERE species_id = 3 AND plant_part = 'Fruit'")[0][0]
        self.assertTrue(url.startswith("/uploads/") and url.endswith(".png"))
        self.assertEqual(c.get(url).status_code, 200)
        self.assertIn("<img", c.get("/species/3").get_data(as_text=True))

    # ---------------------------------------------------------------- MongoDB: observations and sightings
    def test_15_observation_saved_and_validated(self):
        c = self.client()
        good = {"species_id": "1", "region_id": "1", "observer": "Test Observer", "date": "2026-05-01", "lat": "12.5", "lon": "76.0",
                "girth_m": "1.5", "height_m": "20", "notes": "Fine tree"}
        n0 = self.env.mongo_db.field_observations.count_documents({})
        r = self.post(c, "/observe", good, follow_redirects=True)
        self.assertIn("was saved", r.get_data(as_text=True))
        self.assertEqual(self.env.mongo_db.field_observations.count_documents({}), n0 + 1)
        doc = self.env.mongo_db.field_observations.find_one({"_id": f"OBS{n0 + 1:03d}"})
        self.assertEqual((doc["species_id"], doc["gps"], doc["girth_m"]), (1, [12.5, 76.0], 1.5))
        bad_cases = [dict(good, species_id="999"), dict(good, region_id="999"), dict(good, lat="60"), dict(good, lon="10"),
                     dict(good, date="2999-01-01"), dict(good, observer="x"), dict(good, girth_m="500"), dict(good, notes="n" * 501)]
        for bad in bad_cases:
            r = self.post(c, "/observe", bad)
            self.assertEqual(r.status_code, 200)
            self.assertIn("Nothing was saved", r.get_data(as_text=True))
        self.assertEqual(self.env.mongo_db.field_observations.count_documents({}), n0 + 1)

    def test_16_notes_cannot_run_script(self):
        c = self.client()
        payload = "<script>alert(1)</script>"
        r = self.post(c, "/observe", {"species_id": "2", "region_id": "1", "observer": "Xss Tester", "date": "2026-05-02",
                                      "lat": "12", "lon": "76", "notes": payload}, follow_redirects=True)
        html = r.get_data(as_text=True)
        self.assertNotIn(payload, html)
        self.assertIn("&lt;script&gt;", html)

    def test_17_sighting_saved_and_aggregated(self):
        c = self.client()
        r = self.post(c, "/sighting", {"species_id": "1", "region_id": "6", "year": "2026", "month": "Aug",
                                       "phenophase": "Flowering", "intensity": "Moderate"}, follow_redirects=True)
        self.assertIn("was saved", r.get_data(as_text=True))
        r = self.post(c, "/sighting", {"species_id": "1", "region_id": "6", "year": "2026", "month": "Smarch",
                                       "phenophase": "Flowering", "intensity": "Moderate"})
        self.assertIn("Choose a month", r.get_data(as_text=True))
        with self.app.app_context():
            from app import mongo
            per_month, ok = mongo.sightings_per_month()
        self.assertTrue(ok)
        self.assertEqual(dict(per_month)["Aug"], 1)

    def test_18_portal_survives_mongo_outage(self):
        class Broken:
            def __getitem__(self, name):
                raise RuntimeError("mongo down")
        cfg = self.env.app_config()
        cfg["MONGO_CLIENT"] = Broken()
        app = create_app(cfg)
        c = app.test_client()
        r = c.get("/species/8")
        self.assertEqual(r.status_code, 200)
        self.assertIn("not reachable", r.get_data(as_text=True))
        self.assertEqual(c.get("/dashboard").status_code, 200)

    def test_19_role_switch_blocks_direct_access(self):
        # the portal login itself has no rights; only the per-request SET LOCAL ROLE gives access
        with psycopg.connect(self.env.web_dsn) as conn:
            with self.assertRaises(psycopg.errors.InsufficientPrivilege):
                conn.execute("SELECT * FROM species")

    # ---------------------------------------------------------------- region map API
    def test_20_region_api_ranks_native_trees_first(self):
        c = self.client()
        d = c.get("/api/region?states=Karnataka,Kerala").get_json()
        want = self.sql("SELECT count(DISTINCT d.species_id) FROM species_distribution d JOIN region r USING (region_id) WHERE r.state_name IN ('Karnataka','Kerala')")[0][0]
        self.assertEqual(d["totals"]["species"], want)
        self.assertEqual(len(d["trees"]), want)
        fits = [t["fit"] for t in d["trees"]]
        self.assertEqual(fits, sorted(fits, reverse=True))
        self.assertTrue(all(t["fit"] <= 70 for t in d["trees"] if t["introduced"]))        # introduced-only trees are held back
        self.assertGreaterEqual(d["trees"][0]["fit"], 90)
        self.assertFalse(d["trees"][0]["introduced"])
        self.assertTrue(d["mongo"]["ok"])
        self.assertEqual(d["mongo"]["observations"], self.env.mongo_db.field_observations.count_documents({"region_id": {"$in": [1, 2]}}))
        self.assertEqual(c.get("/api/region").status_code, 400)
        self.assertEqual(c.get("/api/region?states=Atlantis").status_code, 400)
        self.assertEqual(c.get("/api/region?states=%27%3B+DROP+TABLE+species%3B--").status_code, 400)
        self.assertEqual(self.sql("SELECT count(*) FROM species")[0][0], 223)

    def test_21_region_filters(self):
        c = self.client()
        thr = c.get("/api/region?states=Karnataka&threatened=1").get_json()["trees"]
        self.assertTrue(thr and all(t["status"] in ("CR", "EN", "VU") for t in thr))
        nat = c.get("/api/region?states=Karnataka,Kerala&native=1").get_json()["trees"]
        allt = c.get("/api/region?states=Karnataka,Kerala").get_json()["trees"]
        self.assertLess(len(nat), len(allt))
        self.assertTrue(all(not t["introduced"] for t in nat))
        hab = c.get("/api/region?states=Karnataka&habitat=Myristica+Swamp").get_json()["trees"]
        self.assertTrue(hab and all("Myristica Swamp" in t["habitats"] for t in hab))
        small = c.get("/api/region?states=Karnataka&max_height=10").get_json()["trees"]
        self.assertTrue(small and all(t["height"] <= 10 for t in small))
        st = c.get("/api/region?states=Karnataka&status=CR&status=EN").get_json()["trees"]
        self.assertTrue(st and {t["status"] for t in st} <= {"CR", "EN"})
        end = c.get("/api/region?states=Karnataka,Kerala&endemic=1").get_json()["trees"]
        self.assertTrue(end and all(t["endemic"] for t in end))
        leaf = c.get("/api/region?states=Uttarakhand&leaf=Evergreen+conifer").get_json()["trees"]
        self.assertTrue(leaf and all(t["leaf"] == "Evergreen conifer" for t in leaf))

    def test_22_region_csv_and_species_finder(self):
        c = self.client()
        r = c.get("/region.csv?states=Goa,Maharashtra&threatened=1")
        self.assertEqual(r.status_code, 200)
        lines = r.get_data(as_text=True).strip().splitlines()
        n = len(c.get("/api/region?states=Goa,Maharashtra&threatened=1").get_json()["trees"])
        self.assertEqual(len(lines), n + 1)
        self.assertTrue(lines[0].startswith("common_name,scientific_name,sanskrit_name,family"))
        self.assertEqual(c.get("/region.csv").status_code, 400)
        names = c.get("/api/species_names").get_json()
        self.assertEqual(len(names), 223)
        d = c.get("/api/species/8/states").get_json()
        self.assertEqual(d["species"]["common"], "White Dammar")
        self.assertEqual({s["state"] for s in d["states"]}, {"Kerala", "Karnataka"})
        self.assertTrue(all(s["nativity"] == "Endemic" for s in d["states"]))
        self.assertEqual(c.get("/api/species/99999/states").status_code, 404)

    def test_23_map_assets_and_source_labels(self):
        c = self.client()
        page = c.get("/map").get_data(as_text=True)
        for needle in ("leaflet", "/static/map.js", 'id="btn-draw"', 'id="finder"', "PostgreSQL", "MongoDB"):
            self.assertIn(needle, page)
        import json
        geo = json.loads((ROOT / "app" / "static" / "data" / "india_states.geojson").read_text(encoding="utf-8"))
        self.assertEqual(len(geo["features"]), 36)
        self.assertEqual(c.get("/static/data/india_states.geojson").status_code, 200)
        js = (ROOT / "app" / "static" / "map.js").read_text(encoding="utf-8")
        self.assertNotIn("innerHTML", js)                                                   # database text is never inserted as HTML
        detail = c.get("/species/8").get_data(as_text=True)
        self.assertIn("src pg", detail)
        self.assertIn("src mongo", detail)
        self.assertIn("Show on the map", detail)
        self.assertIn("src pg", c.get("/").get_data(as_text=True))
        self.assertIn("src mongo", c.get("/dashboard").get_data(as_text=True))
        # no inline styles or scripts: the Content-Security-Policy would block them
        for url in ("/", "/species", "/species/8", "/map", "/dashboard", "/compare?id=1&id=2", "/observe"):
            html = c.get(url).get_data(as_text=True)
            self.assertNotIn(' style="', html, url)
            self.assertNotRegex(html, r"<script(?![^>]*\bsrc=)", url)

    # ---------------------------------------------------------------- Ayurvedic data, plots and elevation
    def test_24_ayurvedic_groups(self):
        c = self.client()
        d = c.get("/species?use=Dashamoola").get_data(as_text=True)
        self.assertIn("5 species match", d)
        for name in ("Bael", "Gamhar", "Headache tree", "Midnight horror", "Parul"):
            self.assertIn(name, d)
        self.assertIn("3 species match", c.get("/species?use=Triphala").get_data(as_text=True))
        self.assertIn("5 species match", c.get("/species?use=Panchavalkala").get_data(as_text=True))
        n_any = self.sql("SELECT count(DISTINCT species_id) FROM species_traditional_use")[0][0]
        self.assertGreater(n_any, 50)
        self.assertIn(f"{n_any} species match", c.get("/species?use=any").get_data(as_text=True))
        self.assertIn("223 species in the database", c.get("/species?use=Nonsense").get_data(as_text=True))
        sid = self.sql("SELECT species_id FROM species WHERE scientific_name = 'Terminalia chebula'")[0][0]
        page = c.get(f"/species/{sid}").get_data(as_text=True)
        self.assertIn("Traditional use in Ayurveda", page)
        self.assertIn("Triphala", page)
        self.assertIn("Haritaki", page)                       # Sanskrit name
        self.assertIn("not medical advice", page)
        self.assertIn("Charaka and Sushruta Samhitas", page)
        sanskrit = self.sql("SELECT count(*) FROM species_local_name WHERE language = 'Sanskrit'")[0][0]
        self.assertGreater(sanskrit, 60)

    def test_25_plot_uses_site_elevation(self):
        import app.public as pub
        calls = []
        real = pub.fetch_elevation
        pub.fetch_elevation = lambda lat, lon: calls.append((lat, lon)) or 805.4
        try:
            c = self.client()
            base = c.get("/api/region?states=Karnataka").get_json()
            plot = c.get("/api/region?states=Karnataka&lat=12.9243&lon=77.5001").get_json()
            self.assertEqual(plot["site"]["elevation_m"], 805)
            self.assertEqual(calls, [(12.9243, 77.5001)])
            self.assertIsNone(base["site"])
            self.assertTrue(all(t["elev_ok"] is None for t in base["trees"]))
            ok = [t for t in plot["trees"] if t["elev_ok"]]
            bad = [t for t in plot["trees"] if t["elev_ok"] is False]
            self.assertTrue(ok and bad)
            self.assertGreater(min(t["fit"] for t in ok), 0)
            # a tree whose habitat does not cover 805 m must not outrank an otherwise equal tree that does
            by_id = {t["id"]: t for t in base["trees"]}
            for t in plot["trees"]:
                if t["elev_ok"] is False and not t["introduced"]:
                    self.assertLessEqual(t["fit"], by_id[t["id"]]["fit"])
            self.assertTrue(any(h["fits"] for h in plot["habitats"]))
            # outside India or missing coordinates: no elevation call
            n = len(calls)
            self.assertIsNone(c.get("/api/region?states=Karnataka&lat=51.5&lon=-0.1").get_json()["site"])
            self.assertIsNone(c.get("/api/region?states=Karnataka&lat=abc&lon=77").get_json()["site"])
            self.assertEqual(len(calls), n)
            # the CSV carries the elevation match and Ayurvedic groups
            lines = c.get("/region.csv?states=Karnataka&lat=12.9243&lon=77.5001&use=Triphala").get_data(as_text=True).strip().splitlines()
            self.assertIn("fits_site_elevation", lines[0])
            self.assertEqual(len(lines), 1 + len(c.get("/api/region?states=Karnataka&use=Triphala").get_json()["trees"]))
            self.assertTrue(all("Triphala" in row for row in lines[1:]))
        finally:
            pub.fetch_elevation = real

    def test_26_elevation_service_failure_is_harmless(self):
        import app.public as pub
        pub._ELEVATION_CACHE.clear()
        real = pub.urllib.request.urlopen
        def boom(*a, **k):
            raise OSError("offline")
        pub.urllib.request.urlopen = boom
        try:
            d = self.client().get("/api/region?states=Kerala&lat=10.5&lon=76.3").get_json()
        finally:
            pub.urllib.request.urlopen = real
        self.assertIsNone(d["site"]["elevation_m"])
        self.assertTrue(d["trees"])
        self.assertTrue(all(t["elev_ok"] is None for t in d["trees"]))

    def test_27_map_plot_support_in_page_and_script(self):
        c = self.client()
        page = c.get("/map").get_data(as_text=True)
        for needle in ("Draw a plot", "#p=12.9198,77.4955", 'id="f-use"', "Dashamoola", "p-plot"):
            self.assertIn(needle, page)
        js = (ROOT / "app" / "static" / "map.js").read_text(encoding="utf-8")
        for needle in ("parsePlot", "plotStates", "squareAround", "#p=", "hashchange", "elevation_m"):
            self.assertIn(needle, js)
        self.assertNotIn("innerHTML", js)
        csp = c.get("/map").headers["Content-Security-Policy"]
        self.assertIn("connect-src 'self'", csp)                # elevation is fetched by the server, not the browser
        self.assertNotIn("open-meteo", csp)
        self.assertIn("server.arcgisonline.com", csp)
        js2 = (ROOT / "app" / "static" / "map.js").read_text(encoding="utf-8")
        self.assertIn("World_Street_Map", js2)                     # default base map (needs no key)
        self.assertNotIn("cartocdn", js2)                          # CARTO tiles now need an API key
        self.assertIn("tile.openstreetmap.org", js2)               # still available in the layer switcher

    # ---------------------------------------------------------------- climate, PDF, photos, provenance, quality pages
    def test_28_climate_score_function(self):
        import app.public as pub
        hab = {"rain_min_mm": 1000, "rain_max_mm": 1500, "temp_min_c": 22, "temp_max_c": 28}
        self.assertEqual(pub.climate_score({"rain_mm": 1200, "temp_c": 25}, hab), 1.0)
        self.assertAlmostEqual(pub.climate_score({"rain_mm": 800, "temp_c": 25}, hab), 0.5)         # 200 mm below, tolerance 400
        self.assertAlmostEqual(pub.climate_score({"rain_mm": 1200, "temp_c": 20}, hab), 0.5)        # 2 C below, tolerance 4
        self.assertAlmostEqual(pub.climate_score({"rain_mm": 800, "temp_c": 20}, hab), 0.5)         # the weaker of the two
        self.assertEqual(pub.climate_score({"rain_mm": 300, "temp_c": 25}, hab), 0.0)
        self.assertIsNone(pub.climate_score({"rain_mm": 1, "temp_c": 1}, {"rain_min_mm": None, "rain_max_mm": None, "temp_min_c": None, "temp_max_c": None}))
        from decimal import Decimal
        self.assertEqual(pub.climate_score({"rain_mm": 1200, "temp_c": 25.0}, dict(hab, temp_min_c=Decimal("22.0"), temp_max_c=Decimal("28.0"))), 1.0)

    def test_29_plot_fit_uses_climate(self):
        import app.public as pub
        real_e, real_c = pub.fetch_elevation, pub.fetch_climate
        pub.fetch_elevation = lambda lat, lon: 805.0
        pub.fetch_climate = lambda lat, lon: {"rain_mm": 1252, "temp_c": 23.6, "years": 5}
        try:
            c = self.client()
            d = c.get("/api/region?states=Karnataka&lat=12.9243&lon=77.5001").get_json()
            self.assertEqual(d["site"]["climate"]["rain_mm"], 1252)
            self.assertIn("ERA5", d["site"]["climate_source"])
            by_sci = {t["sci"]: t for t in d["trees"]}
            dry = by_sci["Phyllanthus emblica"]                        # dry/moist deciduous forest: rain 900-2000, 22-30 C
            wet = by_sci["Cullenia exarillata"]                        # wet evergreen only: rain 2500+, far from 1252 mm
            self.assertEqual(dry["climate_ok"], 1.0)
            self.assertEqual(wet["climate_ok"], 0.0)
            self.assertGreater(dry["fit"], wet["fit"] + 25)
            self.assertTrue(all(t["climate_ok"] is not None and 0 <= t["climate_ok"] <= 1 for t in d["trees"]))
            self.assertTrue(all(t["photo"] is None or t["photo"].startswith("https://") for t in d["trees"]))
            # elevation and climate both used: fit = 30% coverage + 20% abundance + 20% elevation + 30% climate
            self.assertLessEqual(max(t["fit"] for t in d["trees"]), 100)
            pub.fetch_climate = lambda lat, lon: None                    # service down: falls back to elevation-only scoring
            d2 = c.get("/api/region?states=Karnataka&lat=12.9243&lon=77.5001").get_json()
            self.assertIsNone(d2["site"]["climate"])
            self.assertTrue(all(t["climate_ok"] is None for t in d2["trees"]))
        finally:
            pub.fetch_elevation, pub.fetch_climate = real_e, real_c

    def test_30_planting_plan_pdf(self):
        import io
        import pypdf
        import app.public as pub
        real_e, real_c = pub.fetch_elevation, pub.fetch_climate
        pub.fetch_elevation = lambda lat, lon: 805.0
        pub.fetch_climate = lambda lat, lon: {"rain_mm": 1252, "temp_c": 23.6, "years": 5}
        try:
            c = self.client()
            plot = "12.9198,77.4955;12.9198,77.5047;12.9288,77.5047;12.9288,77.4955"
            r = c.get(f"/plan.pdf?states=Karnataka&p={plot}&native=1")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.mimetype, "application/pdf")
            self.assertTrue(r.data.startswith(b"%PDF"))
            text = "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(r.data)).pages)
            for needle in ("Planting plan", "99.34 ha", "805 m", "1252 mm", "Karnataka", "Native and endemic only", "Phyllanthus emblica",
                           "Amalaki", "shortlist", "not a planting recommendation", "Data sources"):
                self.assertIn(needle, text)
            self.assertNotIn("Ficus microcarpa", text)                    # introduced trees are filtered out by native=1
            # states only (no plot): still works, says no elevation or climate was used
            r2 = c.get("/plan.pdf?states=Goa")
            self.assertEqual(r2.status_code, 200)
            self.assertIn("No plot elevation or climate", "\n".join(p.extract_text() for p in pypdf.PdfReader(io.BytesIO(r2.data)).pages))
            self.assertEqual(c.get("/plan.pdf").status_code, 400)
            self.assertEqual(c.get("/plan.pdf?states=Atlantis").status_code, 400)
            bad = c.get("/plan.pdf?states=Goa&p=1,2;3,4;5,6")                # outside India: the outline is ignored, not trusted
            self.assertEqual(bad.status_code, 200)
        finally:
            pub.fetch_elevation, pub.fetch_climate = real_e, real_c

    def test_31_photos_have_credit_and_licence(self):
        rows = self.sql("SELECT species_id, image_url, plant_part, credit, source_url FROM species_image WHERE image_no = 10")
        self.assertGreaterEqual(len(rows), 190)
        for sid, url, part, credit, source in rows:
            self.assertTrue(url.startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")), url)
            self.assertNotIn("utm_", url)
            self.assertEqual(part, "Other")
            self.assertTrue(credit and ("CC" in credit or "ublic" in credit or "PD" in credit), (sid, credit))   # a licence is always shown
            self.assertTrue(source.startswith("https://"))
        self.assertEqual(self.sql("SELECT count(*) FROM species_photo")[0][0], len(rows))
        have = self.sql("SELECT s.species_id, s.common_name FROM species s JOIN species_photo p USING (species_id) ORDER BY 1 LIMIT 1")[0]
        page = self.client().get(f"/species/{have[0]}").get_data(as_text=True)
        self.assertIn("Photo:", page)
        self.assertIn("upload.wikimedia.org", page + "thumb.wikimedia.org")
        none = self.sql("SELECT s.species_id FROM species s LEFT JOIN species_photo p USING (species_id) WHERE p.species_id IS NULL LIMIT 1")[0][0]
        self.assertIn("No openly licensed photograph", self.client().get(f"/species/{none}").get_data(as_text=True))
        csp = self.client().get("/").headers["Content-Security-Policy"]
        self.assertIn("upload.wikimedia.org", csp)
        self.assertIn("thumb.wikimedia.org", csp)

    def test_32_provenance_for_every_species(self):
        n = self.sql("SELECT count(*) FROM species")[0][0]
        self.assertEqual(self.sql("SELECT count(*) FROM species_provenance")[0][0], n)
        groups = dict(self.sql("SELECT added_from, count(*) FROM species_provenance GROUP BY added_from"))
        for g in ("Original sample", "Ayurvedic tree groups", "Himalayan flora", "Western Ghats flora", "Mangrove and coastal flora",
                  "Arid-zone flora", "Ayurvedic materia medica", "Temple and avenue trees", "Compiled sample"):
            self.assertIn(g, groups)
        self.assertEqual(groups["Original sample"], 19)
        self.assertGreaterEqual(n, 200)
        refs = self.sql("SELECT reference FROM species_provenance WHERE added_from <> 'Original sample'")
        self.assertTrue(all("erify" in r[0] for r in refs))               # every added record names what to verify it with
        sid = self.sql("SELECT species_id FROM species WHERE scientific_name = 'Cullenia exarillata'")[0][0]
        page = self.client().get(f"/species/{sid}").get_data(as_text=True)
        for needle in ("Where this record comes from", "Western Ghats flora", "Ramesh and Pascal", "Wikidata"):
            self.assertIn(needle, page)
        rain = self.sql("SELECT count(*) FROM habitat WHERE habitat_id <= 18 AND (rain_min_mm IS NULL OR rain_max_mm > 9000 OR rain_min_mm > rain_max_mm OR temp_min_c > temp_max_c)")[0][0]
        self.assertEqual(rain, 0)
        self.assertEqual(self.sql("SELECT count(*) FROM habitat WHERE habitat_id <= 18 AND rain_min_mm IS NOT NULL AND temp_min_c IS NOT NULL")[0][0], 18)

    def test_33_data_quality_and_sources_pages(self):
        c = self.client()
        q = c.get("/quality")
        self.assertEqual(q.status_code, 200)
        html = q.get_data(as_text=True)
        n_ne = self.sql("SELECT count(*) FROM species s JOIN conservation_status cs USING (status_id) WHERE cs.iucn_code = 'NE'")[0][0]
        n_nophoto = self.sql("SELECT count(*) FROM species s LEFT JOIN species_photo p USING (species_id) WHERE p.species_id IS NULL")[0][0]
        self.assertIn(f"No photograph ({n_nophoto})", html)
        self.assertIn(f"No IUCN category found, NE ({n_ne})", html)
        for needle in ("Never seen in the field", "Recorded in only one state", "By source group", "Himalayan flora", "Sources and method"):
            self.assertIn(needle, html)
        self.assertIn("Vateria indica", html)                            # original sample status that differs from the lookup (CR vs VU)
        s = c.get("/sources")
        self.assertEqual(s.status_code, 200)
        text = s.get_data(as_text=True)
        for needle in ("Dashamoola", "Triphala", "Panchavalkala", "Champion and Seth", "Gamble", "Brandis", "Kirtikar and Basu",
                       "not a record of pages that were consulted", "Replantio", "Open-Meteo", "Wikimedia Commons"):
            self.assertIn(needle, text)
        self.assertIn("quality", c.get("/").get_data(as_text=True).lower())        # linked from the navigation and footer


if __name__ == "__main__":
    unittest.main(verbosity=2)
