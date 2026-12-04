"""Download New Smyrna Beach area roads from OpenStreetMap (Overpass API) and save a compact data/roads.json."""
import json, os, sys, time, urllib.parse, urllib.request

AREA = "28.97,-81.00,29.08,-80.86"  # south,west,north,east
HW = "motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|residential|unclassified|living_street"
QUERY = f'[out:json][timeout:120];way["highway"~"^({HW})$"]({AREA});out tags geom;'
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
KEEP = ("name", "highway", "maxspeed", "ref")

def fetch():
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    for attempt in range(6):
        for ep in ENDPOINTS:
            try:
                req = urllib.request.Request(ep, data=body, headers={"User-Agent": "cart-roads-data-builder/1.0 (github.com/texaslhf/cart-roads)"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    return json.load(r)
            except Exception as e:
                print(f"{ep} failed: {e}", file=sys.stderr)
        time.sleep(30)
    sys.exit("All Overpass endpoints failed")

def compact(raw):
    out = []
    for e in raw.get("elements", []):
        if e.get("type") != "way" or "geometry" not in e:
            continue
        tags = {k: v for k, v in e.get("tags", {}).items() if k in KEEP}
        out.append({"t": tags, "g": [[round(p["lat"], 5), round(p["lon"], 5)] for p in e["geometry"]]})
    return out

if __name__ == "__main__":
    raw = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    ways = compact(raw)
    if len(ways) < 500:
        sys.exit(f"Only {len(ways)} roads returned, refusing to overwrite data")
    os.makedirs("data", exist_ok=True)
    with open("data/roads.json", "w") as f:
        json.dump({"updated": time.strftime("%Y-%m-%d"), "area": AREA, "ways": ways}, f, separators=(",", ":"))
    print(f"Saved {len(ways)} roads, {sum(1 for w in ways if 'maxspeed' in w['t'])} with speed limits")
