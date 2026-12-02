"""MongoDB access (field observations and seasonal sightings). Every function degrades gracefully if MongoDB is down."""
import re

from flask import current_app

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def _db():
    app = current_app
    client = app.config.get("MONGO_CLIENT")
    if client is None:
        client = app.extensions.get("mongo_client")
        if client is None:
            from pymongo import MongoClient
            client = MongoClient(app.config["MONGO_URI"], serverSelectionTimeoutMS=1500)
            app.extensions["mongo_client"] = client
    return client[app.config["MONGO_DB"]]


def safe(fn, default):
    """Run fn(); return (result, True) or (default, False) when MongoDB is unreachable."""
    try:
        return fn(), True
    except Exception:
        return default, False


def observations_for(species_id):
    return safe(lambda: list(_db().field_observations.find({"species_id": species_id}).sort("date", -1)), [])


def sightings_for(species_id):
    return safe(lambda: list(_db().seasonal_sightings.find({"species_id": species_id})), [])


def all_observations():
    return safe(lambda: list(_db().field_observations.find({})), [])


def all_sightings():
    return safe(lambda: list(_db().seasonal_sightings.find({})), [])


def counts():
    """Number of documents in each MongoDB collection (for the home page)."""
    def run():
        db = _db()
        return {"field_observations": db.field_observations.count_documents({}),
                "seasonal_sightings": db.seasonal_sightings.count_documents({})}
    return safe(run, {"field_observations": 0, "seasonal_sightings": 0})


def sightings_per_month():
    """MongoDB aggregation pipeline: number of sightings per month."""
    def run():
        rows = _db().seasonal_sightings.aggregate([{"$group": {"_id": "$month", "n": {"$sum": 1}}}])
        got = {r["_id"]: r["n"] for r in rows}
        return [(m, got.get(m, 0)) for m in MONTHS]
    return safe(run, [(m, 0) for m in MONTHS])


def observations_per_region():
    def run():
        rows = _db().field_observations.aggregate([{"$group": {"_id": "$region_id", "n": {"$sum": 1}}}])
        return {r["_id"]: r["n"] for r in rows}
    return safe(run, {})


def _next_id(coll, prefix):
    nums = [int(m.group(1)) for d in coll.find({}, {"_id": 1}) if (m := re.fullmatch(prefix + r"(\d+)", str(d["_id"])))]
    return f"{prefix}{(max(nums) if nums else 0) + 1:03d}"


def add_observation(doc):
    def run():
        coll = _db().field_observations
        doc["_id"] = _next_id(coll, "OBS")
        coll.insert_one(doc)
        return doc["_id"]
    return safe(run, None)


def add_sighting(doc):
    def run():
        coll = _db().seasonal_sightings
        doc["_id"] = _next_id(coll, "SGT")
        coll.insert_one(doc)
        return doc["_id"]
    return safe(run, None)
