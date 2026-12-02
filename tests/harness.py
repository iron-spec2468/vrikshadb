"""Test harness: an embedded PostgreSQL 16 (pixeltable-pgserver) + mongomock, built with the real setup code.

Needs:  pip install pixeltable-pgserver mongomock
The embedded server has no pgcrypto extension, so tests/pgcrypto_shim.sql stands in for crypt()/gen_salt()."""
import sys
import tempfile
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import setup_db  # noqa: E402

WEB_PASSWORD = "test-web-password"
DEMO_PASSWORD = "Test-Demo-Pass-1"
DBNAME = "vrikshadb_test"


class Env:
    def __init__(self):
        import mongomock
        import pixeltable_pgserver as pgserver
        self.tmp = tempfile.mkdtemp(prefix="vk_pg_")
        self.server = pgserver.get_server(self.tmp + "/data", cleanup_mode="delete")
        self.admin_dsn = self.server.get_uri()
        info = psycopg.conninfo.conninfo_to_dict(self.admin_dsn)
        self.web_dsn = f"postgresql://vk_web:{WEB_PASSWORD}@{info['host']}:{info.get('port', 5432)}/{DBNAME}"
        self.super_dsn = psycopg.conninfo.make_conninfo(self.admin_dsn, dbname=DBNAME)
        self.counts = setup_db.setup_postgres(self.admin_dsn, DBNAME, WEB_PASSWORD, DEMO_PASSWORD, reset=True,
                                              shim=str(ROOT / "tests" / "pgcrypto_shim.sql"))
        self.mongo = mongomock.MongoClient()
        self.mongo_db = self.mongo["vrikshadb"]
        # mongomock does not enforce $jsonSchema validators; the portal validates before inserting anyway
        for name, docs in __import__("json").loads((ROOT / "sql" / "mongo_seed.json").read_text("utf-8")).items():
            self.mongo_db[name].insert_many(docs)

    def app_config(self):
        return {"TESTING": True, "PG_DSN": self.web_dsn, "MONGO_CLIENT": self.mongo, "MONGO_DB": "vrikshadb",
                "SECRET_KEY": "test-secret", "UPLOAD_DIR": tempfile.mkdtemp(prefix="vk_up_")}

    def stop(self):
        try:
            self.server.cleanup()
        except Exception:
            pass
