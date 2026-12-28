"""Cache the NYC road extract for OSRM and local address search."""
import shutil
from pathlib import Path
from urllib.request import urlopen

target = Path("/map/NewYork.osm.pbf")
local = Path("/input") / target.name
if not target.is_file():
    temp = target.with_suffix(".part")
    if local.is_file():
        shutil.copyfile(local, temp)
    else:
        url = f"https://download.bbbike.org/osm/bbbike/NewYork/{target.name}"
        print(f"Downloading {url}", flush=True)
        with urlopen(url, timeout=120) as response, temp.open("wb") as out:
            shutil.copyfileobj(response, out)
            length = response.headers.get("Content-Length")
            if length and out.tell() != int(length):
                raise IOError("Incomplete road extract. Retry Docker Compose.")
    with temp.open("rb") as src:
        if b"OSMHeader" not in src.read(64):
            raise ValueError("Invalid NewYork.osm.pbf")
    temp.replace(target)
