"""Find an openly licensed photograph for each species from Wikipedia / Wikimedia Commons.

    python scripts/fetch_photos.py            # looks up species that are not cached yet
    python scripts/fetch_photos.py --refresh  # looks up everything again

For every scientific name the lead image of its English Wikipedia article is taken, then Wikimedia Commons is asked for the
photographer and the licence. Only Creative Commons (CC BY, CC BY-SA, CC0) and public-domain files are kept; maps, drawings
and SVG files are skipped. The result is cached in scripts/photo_cache.json and turned into rows by build_extra_data.py.
Only scientific names are sent to Wikimedia."""
import hashlib
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import extra_data  # noqa: E402

UA = {"User-Agent": "VrikshaDB-student-project/1.0 (educational database project)"}
CACHE = HERE / "photo_cache.json"
SKIP = re.compile(r"(map|distribution|range|locator|diagram|drawing|illustration|plate|herbarium|\.svg$)", re.I)
OK_LICENSE = re.compile(r"^(CC BY(-SA)?( \d\.\d)?|CC0|Public domain|PD)", re.I)


def get(url, params):
    full = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(full, headers=UA), timeout=40) as r:
                return json.load(r)
        except Exception:
            time.sleep(3 * (attempt + 1))
    return {}


def existing_names():
    text = (HERE.parent / "sql" / "data.sql").read_text(encoding="utf-8")
    block = text.split("INSERT INTO species (")[1].split("INSERT INTO species_local_name")[0]
    return re.findall(r"\(\d+,'([A-Z][a-z]+ [a-z-]+)'", block)


def lead_images(names):
    """Wikipedia: scientific name -> (article title, file name, thumbnail url)."""
    out = {}
    for i in range(0, len(names), 20):
        chunk = names[i:i + 20]
        d = get("https://en.wikipedia.org/w/api.php", {"action": "query", "format": "json", "redirects": 1, "prop": "pageimages|info",
                                                      "piprop": "thumbnail|name", "pithumbsize": 500, "inprop": "url", "titles": "|".join(chunk)})
        q = d.get("query", {})
        to_title = {n: n for n in chunk}
        for key in ("normalized", "redirects"):
            for m in q.get(key, []):
                for n, t in list(to_title.items()):
                    if t == m["from"]:
                        to_title[n] = m["to"]
        pages = {p["title"]: p for p in q.get("pages", {}).values() if "missing" not in p}
        for n in chunk:
            p = pages.get(to_title[n])
            if p and p.get("pageimage") and p.get("thumbnail"):
                out[n] = (p["title"], p["pageimage"], p["thumbnail"]["source"], p.get("fullurl", ""))
        time.sleep(0.4)
    return out


def licences(files):
    """Commons: file name -> (artist, licence short name, licence url)."""
    out = {}
    names = sorted(set(files))
    for i in range(0, len(names), 20):
        chunk = names[i:i + 20]
        d = get("https://commons.wikimedia.org/w/api.php", {"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "extmetadata",
                                                            "titles": "|".join("File:" + f for f in chunk)})
        for p in d.get("query", {}).get("pages", {}).values():
            info = (p.get("imageinfo") or [{}])[0].get("extmetadata", {})
            title = p.get("title", "")[5:].replace(" ", "_")
            artist = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", info.get("Artist", {}).get("value", "")))).strip()
            out[title] = (artist or "Unknown author", info.get("LicenseShortName", {}).get("value", ""),
                          info.get("LicenseUrl", {}).get("value", ""))
        time.sleep(0.4)
    return out


def wikidata_images(names):
    """Fallback: the image attached to the species' Wikidata item (property P18). name -> file name."""
    values = " ".join('"' + n + '"' for n in names)
    sparql = "SELECT ?name ?img WHERE { VALUES ?name { " + values + " } ?item wdt:P225 ?name . ?item wdt:P18 ?img }"
    d = get("https://query.wikidata.org/sparql", {"query": sparql, "format": "json"})
    out = {}
    for b in d.get("results", {}).get("bindings", []):
        fname = urllib.parse.unquote(b["img"]["value"].rsplit("/", 1)[-1])
        out.setdefault(b["name"]["value"], fname)
    return out


def commons_thumb(fname, width=500):
    f = fname.replace(" ", "_")
    h = hashlib.md5(f.encode("utf-8")).hexdigest()
    return f"https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{urllib.parse.quote(f)}/{width}px-{urllib.parse.quote(f)}"


def main():
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() and "--refresh" not in sys.argv else {}
    names = [n for n in sorted(set(existing_names()) | {s["sci"] for s in extra_data.SPECIES}) if n not in cache]
    leads = lead_images(names) if names else {}
    lic = licences([v[1].replace(" ", "_") for v in leads.values()]) if leads else {}
    for n in names:
        if n not in leads:
            cache[n] = {"status": "no Wikipedia image"}
            continue
        title, fname, thumb, page = leads[n]
        artist, lname, lurl = lic.get(fname.replace(" ", "_"), ("", "", ""))
        if SKIP.search(fname):
            cache[n] = {"status": "image is a map or drawing", "file": fname}
        elif not OK_LICENSE.match(lname or ""):
            cache[n] = {"status": "licence not accepted: " + (lname or "unknown"), "file": fname}
        else:
            cache[n] = {"status": "ok", "file": fname, "thumb": thumb, "artist": artist, "license": lname, "license_url": lurl,
                        "page": page or "https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"))}
    # fallback for species without a Wikipedia image
    missing = [n for n, v in cache.items() if v["status"] == "no Wikipedia image"]
    if missing:
        found = wikidata_images(missing)
        lic2 = licences(list(found.values()))
        for n in missing:
            fname = found.get(n)
            if not fname:
                cache[n] = {"status": "no image found"}
                continue
            artist, lname, lurl = lic2.get(fname.replace(" ", "_"), ("", "", ""))
            if SKIP.search(fname) or not fname.lower().endswith((".jpg", ".jpeg", ".png")):
                cache[n] = {"status": "image is a map or drawing", "file": fname}
            elif not OK_LICENSE.match(lname or ""):
                cache[n] = {"status": "licence not accepted: " + (lname or "unknown"), "file": fname}
            else:
                cache[n] = {"status": "ok", "file": fname, "thumb": commons_thumb(fname), "artist": artist, "license": lname,
                            "license_url": lurl, "page": "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(fname.replace(" ", "_"))}
    CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True, ensure_ascii=False), encoding="utf-8")
    ok = sum(1 for v in cache.values() if v["status"] == "ok")
    print(f"{len(names)} looked up now; {ok} of {len(cache)} species have an openly licensed photo")
    from collections import Counter
    print(Counter(v["status"].split(":")[0] for v in cache.values()))
    print("longest thumbnail url:", max((len(v["thumb"]) for v in cache.values() if v.get("thumb")), default=0))


if __name__ == "__main__":
    main()
