"""Look up the IUCN Red List category of every species in Wikidata (property P141, which mirrors the IUCN Red List)
and cache the answer in scripts/iucn_status_cache.json.

    python scripts/verify_iucn.py

Only scientific names are sent to Wikidata's public SPARQL endpoint."""
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extra_data  # noqa: E402

CODES = {"least concern": "LC", "near threatened": "NT", "vulnerable": "VU", "endangered": "EN",
         "critically endangered": "CR", "data deficient": "DD", "extinct in the wild": "EW", "extinct": "EX",
         "not evaluated": "NE"}


def existing_names():
    text = (HERE.parent / "sql" / "data.sql").read_text(encoding="utf-8")
    block = text.split("INSERT INTO species (")[1].split("INSERT INTO species_local_name")[0]
    return re.findall(r"\(\d+,'([A-Z][a-z]+ [a-z-]+)'", block)


def query(names):
    values = " ".join(f'"{n}"' for n in names)
    sparql = ("SELECT ?name ?statusLabel WHERE { VALUES ?name { " + values + " } ?item wdt:P225 ?name . ?item wdt:P141 ?status . "
              'SERVICE wikibase:label { bd:serviceParam wikibase:language "en". } }')
    req = urllib.request.Request("https://query.wikidata.org/sparql", data=urllib.parse.urlencode({"query": sparql, "format": "json"}).encode(),
                                 headers={"User-Agent": "vk-species-check/1.0 (student database project)", "Accept": "application/sparql-results+json"})
    import time
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)["results"]["bindings"]
        except urllib.error.HTTPError as e:
            if e.code != 429 or attempt == 4:
                raise
            time.sleep(40 * (attempt + 1))          # polite back-off when the endpoint asks us to slow down


def gbif_category(name):
    """IUCN category from the GBIF species API (public, no token). Returns a code or None."""
    def get(url):
        req = urllib.request.Request(url, headers={"User-Agent": "vk-species-check/1.0 (student database project)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    try:
        m = get("https://api.gbif.org/v1/species/match?" + urllib.parse.urlencode({"name": name, "kingdom": "Plantae"}))
        key = m.get("acceptedUsageKey") or m.get("usageKey")
        if not key or m.get("matchType") in ("NONE", "HIGHERRANK"):
            return None
        cat = get(f"https://api.gbif.org/v1/species/{key}/iucnRedListCategory").get("code")
        return cat if cat in CODES.values() else None
    except Exception:
        return None


def main():
    all_names = sorted(set(existing_names()) | {s["sci"] for s in extra_data.SPECIES})
    cache_file = HERE / "iucn_status_cache.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() and "--refresh" not in sys.argv else {}
    names = [n for n in all_names if n not in cache]          # only look up what is not cached yet (use --refresh for all)
    if not names:
        print("all", len(all_names), "species already cached")
        return
    found = {}
    for r in query(names):
        code = CODES.get(r["statusLabel"]["value"].lower())
        if code:
            found.setdefault(r["name"]["value"], set()).add(code)
    disagree = {}
    for n in names:
        wd = sorted(found.get(n, []))
        gb = gbif_category(n)
        if wd:
            cache[n] = {"codes": wd, "source": "wikidata"}
            if gb and gb not in wd:
                disagree[n] = {"wikidata": wd, "gbif": gb}
        elif gb:
            cache[n] = {"codes": [gb], "source": "gbif"}
    (HERE / "iucn_status_cache.json").write_text(json.dumps(cache, indent=1, sort_keys=True), encoding="utf-8")
    missing = [n for n in names if n not in cache]
    src = {s: sum(1 for v in cache.values() if v["source"] == s) for s in ("wikidata", "gbif")}
    print(f"{len(names)} species looked up now; {len(cache)} of {len(all_names)} have an IUCN category ({src}); {len(missing)} have none")
    print("Wikidata and GBIF disagree:", disagree)
    print("none found:", missing)


if __name__ == "__main__":
    main()
