"""Build the VrikshaDB databases: PostgreSQL (schema, data, security) and MongoDB (validators + seed).

    python scripts/setup_db.py            # first-time setup (stops if the database already exists)
    python scripts/setup_db.py --reset    # drop and rebuild everything

Settings come from the .env file (copy .env.example to .env first)."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

import psycopg
from psycopg import sql

ROOT = Path(__file__).resolve().parent.parent
SQL = ROOT / "sql"


def load_env():
    p = ROOT / ".env"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


MONGO_VALIDATORS = {
    "field_observations": {"$jsonSchema": {
        "bsonType": "object", "required": ["species_id", "region_id", "observer", "date", "gps"],
        "properties": {
            "species_id": {"bsonType": "int", "minimum": 1}, "region_id": {"bsonType": "int", "minimum": 1},
            "observer": {"bsonType": "string", "minLength": 2, "maxLength": 60},
            "date": {"bsonType": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"},
            "gps": {"bsonType": "array", "minItems": 2, "maxItems": 2},
            "girth_m": {"bsonType": ["double", "int"], "minimum": 0.01, "maximum": 30},
            "height_m": {"bsonType": ["double", "int"], "minimum": 0.1, "maximum": 120},
            "notes": {"bsonType": "string", "maxLength": 500}}}},
    "seasonal_sightings": {"$jsonSchema": {
        "bsonType": "object", "required": ["species_id", "region_id", "year", "month", "phenophase"],
        "properties": {
            "species_id": {"bsonType": "int", "minimum": 1}, "region_id": {"bsonType": "int", "minimum": 1},
            "year": {"bsonType": "int", "minimum": 1900, "maximum": 2100},
            "month": {"enum": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]},
            "phenophase": {"bsonType": "string", "maxLength": 40}, "intensity": {"bsonType": "string"}}}},
}


def seed_mongo(db, reset=True):
    seed = json.loads((SQL / "mongo_seed.json").read_text(encoding="utf-8"))
    for name, docs in seed.items():
        if reset and name in db.list_collection_names():
            db.drop_collection(name)
        if name not in db.list_collection_names():
            db.create_collection(name, validator=MONGO_VALIDATORS[name])
        db[name].insert_many(docs)
    return {k: len(v) for k, v in seed.items()}


def setup_postgres(admin_dsn, dbname, web_password, demo_password, reset=False, shim=None):
    """admin_dsn: connection string of a superuser to the 'postgres' database. shim: path of a test-only
    pgcrypto replacement (used only where the pgcrypto extension is not installed)."""
    with psycopg.connect(admin_dsn, autocommit=True) as c:
        exists = c.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,)).fetchone()
        if exists and not reset:
            sys.exit(f"Database '{dbname}' already exists. Use --reset to drop and rebuild it.")
        if exists:
            c.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(dbname)))
        c.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))
    target = psycopg.conninfo.make_conninfo(admin_dsn, dbname=dbname)
    with psycopg.connect(target, autocommit=True) as c:
        schema = (SQL / "schema.sql").read_text(encoding="utf-8")
        if shim:
            c.execute(Path(shim).read_text(encoding="utf-8"))
            schema = re.sub(r"CREATE EXTENSION IF NOT EXISTS pgcrypto;", "", schema)
        c.execute(schema)
        c.execute((SQL / "data.sql").read_text(encoding="utf-8"))
        if (SQL / "data_extra.sql").exists():                       # the additional species, families, habitats and states
            c.execute((SQL / "data_extra.sql").read_text(encoding="utf-8"))
        c.execute((SQL / "security.sql").read_text(encoding="utf-8"))
        c.execute(sql.SQL("ALTER ROLE vk_web PASSWORD {}").format(sql.Literal(web_password)))
        c.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO vk_web").format(sql.Identifier(dbname)))
        # The sample hashes are placeholders: give the two demo accounts a real bcrypt hash of the demo password.
        c.execute("UPDATE admin SET password_hash = crypt(%s, gen_salt('bf', 12)) WHERE admin_id IN (1, 2)",
                  (demo_password,))
        counts = {t: c.execute(sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(t))).fetchone()[0]
                  for t in ("plant_family", "species", "region", "species_distribution", "audit_log")}
    return counts


def main():
    load_env()
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset", action="store_true", help="drop and rebuild the databases")
    ap.add_argument("--skip-mongo", action="store_true")
    a = ap.parse_args()
    env = os.environ
    for need in ("PG_ADMIN_DSN", "PG_WEB_PASSWORD", "DEMO_ADMIN_PASSWORD"):
        if not env.get(need):
            sys.exit(f"Missing {need}. Copy .env.example to .env and fill it in.")
    counts = setup_postgres(env["PG_ADMIN_DSN"], env.get("PG_DB", "vrikshadb"), env["PG_WEB_PASSWORD"],
                            env["DEMO_ADMIN_PASSWORD"], reset=a.reset)
    print("PostgreSQL ready:", counts)
    if not a.skip_mongo:
        from pymongo import MongoClient
        client = MongoClient(env.get("MONGO_URI", "mongodb://127.0.0.1:27017"), serverSelectionTimeoutMS=3000)
        print("MongoDB ready:", seed_mongo(client[env.get("MONGO_DB", "vrikshadb")]))
    print("Done. Start the portal with:  python run.py")


if __name__ == "__main__":
    main()
