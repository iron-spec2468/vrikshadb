"""Runs sql/tests.sql (18 database tests) on an embedded PostgreSQL built by the real setup scripts.
    python tests/test_db.py"""
import re
import sys
import unittest
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness  # noqa: E402


class DatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = harness.Env()

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()

    def test_sql_tests(self):
        notices = []
        with psycopg.connect(self.env.super_dsn, autocommit=True) as c:
            c.add_notice_handler(lambda n: notices.append(n.message_primary))
            c.execute((harness.ROOT / "sql" / "tests.sql").read_text(encoding="utf-8"))
        results = [m for m in notices if re.match(r"T\d+ (PASS|FAIL)", m)]
        for m in results:
            print("  ", m)
        failed = [m for m in results if " FAIL" in m]
        self.assertEqual(failed, [])
        self.assertEqual(len(results), 21)

    def test_data_loaded(self):
        self.assertEqual(self.env.counts, {"plant_family": 63, "species": 223, "region": 31, "species_distribution": 950, "audit_log": 16})


if __name__ == "__main__":
    unittest.main(verbosity=2)
