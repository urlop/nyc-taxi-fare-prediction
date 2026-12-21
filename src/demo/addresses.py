"""Build a local address and landmark index from the routing extract."""
import re
import sqlite3
from pathlib import Path

import osmium

SOURCE = Path("data/raw/NewYork.osm.pbf")
DB = Path("/cache/addresses.sqlite")
WORDS = {"st": "street", "ave": "avenue", "av": "avenue", "rd": "road", "blvd": "boulevard",
         "w": "west", "e": "east", "n": "north", "s": "south", "sq": "square"}


def tokens(text):
    return [WORDS.get(w, w) for w in re.findall(r"[a-z0-9]+", text.lower())]


def build():
    if DB.exists() and DB.stat().st_mtime > SOURCE.stat().st_mtime:
        return
    tmp = DB.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    db = sqlite3.connect(tmp)
    db.execute("CREATE VIRTUAL TABLE places USING fts5(words,label UNINDEXED,lat UNINDEXED,lon UNINDEXED)")
    processor = osmium.FileProcessor(str(SOURCE), osmium.osm.NODE | osmium.osm.WAY).with_locations()
    for obj in processor.with_filter(osmium.filter.KeyFilter("addr:housenumber", "name")):
        t = obj.tags
        street, number = t.get("addr:street"), t.get("addr:housenumber")
        name = t.get("name") if any(k in t for k in ("shop", "amenity", "tourism", "leisure",
                "building", "railway", "aeroway", "place", "office", "historic")) else None
        address = f"{number} {street}" if number and street else None
        if not (name or address):
            continue
        if obj.is_node():
            lat, lon = obj.location.lat, obj.location.lon
        else:
            pts = [(n.lat, n.lon) for n in obj.nodes if n.location.valid()]
            if not pts:
                continue
            lat, lon = (sum(axis) / len(pts) for axis in zip(*pts))
        if not (40.48 < lat < 40.93 and -74.26 < lon < -73.69):
            continue
        label = ", ".join(filter(None, (name, address, t.get("addr:city"), t.get("addr:postcode"))))
        db.execute("INSERT INTO places VALUES (?,?,?,?)", (" ".join(tokens(label)), label, lat, lon))
    db.commit()
    print("Indexed", db.execute("SELECT count(*) FROM places").fetchone()[0], flush=True)
    db.close()
    tmp.replace(DB)


ISLANDS = {
    103: ("Liberty Island", 40.68986, -74.04518),
    104: ("Ellis Island", 40.69867, -74.03913),
    105: ("Governors Island", 40.68814, -74.01879),
}


# Approximate terminal access points from the local OSM extract.
AIRPORTS = {
    132: ("JFK", "John F Kennedy", {
        "1": (40.643501, -73.789242), "4": (40.644237, -73.783474),
        "5": (40.645928, -73.776659), "8": (40.646575, -73.789864),
    }),
    138: ("LGA", "LaGuardia", {
        "A": (40.773614, -73.884779), "B": (40.772978, -73.872065),
        "C": (40.769803, -73.865268),
    }),
    1: ("EWR", "Newark Liberty", {
        "A": (40.683958, -74.186187), "B": (40.690793, -74.176699),
        "C": (40.695954, -74.177560),
    }),
}


def terminals(zone):
    if zone not in AIRPORTS:
        return []
    code, name, points = AIRPORTS[zone]
    return [dict(label=f"{code} · {name} · Terminal {key}" +
                 (" (parking)" if (code, key) == ("LGA", "C") else ""),
                 lat=lat, lon=lon, terminal=key)
            for key, (lat, lon) in points.items()]


def airport_matches(query):
    words = re.findall(r"[a-z0-9]+", query.lower().replace("la guardia", "laguardia"))
    if not words:
        return []
    matches = []
    for zone, (code, name, _) in AIRPORTS.items():
        aliases = [code.lower(), *name.lower().split(), "airport", "aeropuerto", "terminal"]
        for p in terminals(zone):
            keys = aliases + [p["terminal"].lower(), "t" + p["terminal"].lower()]
            if all(w in keys for w in words[:-1]) and any(k.startswith(words[-1]) for k in keys):
                matches.append(p)
    return matches


def search(query):
    words = tokens(query)[:10]
    if not words:
        return []
    with sqlite3.connect(DB) as db:
        rows = db.execute("SELECT label, lat, lon FROM places WHERE words MATCH ? ORDER BY rank LIMIT 12",
                          (" ".join(words) + "*",)).fetchall()
    islands = [dict(label=name, lat=lat, lon=lon) for name, lat, lon in ISLANDS.values()
               if name.lower().startswith(query.lower().strip().replace("'", ""))]
    return islands + airport_matches(query) + [{"label": label, "lat": lat, "lon": lon} for label, lat, lon in rows
                                      if not any(p["label"] == label for p in islands)]


if __name__ == "__main__":
    build()
