#!/usr/bin/env python3
"""Fixed speed cameras for the TachoX apps, from OpenStreetMap (ODbL, © OpenStreetMap contributors)
and, where a state publishes its own list for free, from that list too (OFFICIAL below).

    python3 tools/radars.py build radars [PL DE ...]   fetch and write radars/<CC>.json and radars/index.json
    python3 tools/radars.py check radars /tmp/old      refuse a build that lost too much against the old one

A country file is {"v":1,"cc":"PL","cams":[[lat*1e5, lon*1e5, limit, course, kind], ...]}
  limit   as on the sign for a truck where the map has one, 0 unknown. mph in GB, km/h elsewhere.
  course  direction of travel that is checked, degrees 0-359, -1 when unknown (then both ways).
  kind    0 one point, 1 average speed section.
Cameras under a limit above 90 km/h (55 mph) are left out: a truck does not go that fast.
A country that cannot be fetched keeps its old file. No limit is guessed: only what the map or the state says.
A camera of a state list is added only where the map has none within 300 m; nothing of the map is taken away. The last
good state list is kept in radars/official/ and used while the state's server does not answer.
"""
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

COUNTRIES = ("PL DE FR ES PT IT NL BE LU AT CH LI CZ SK HU RO BG GR SI HR SE DK FI NO LT LV EE IE GB UA RS BA ME MK AL MD "
             "TR CY BY MT").split()
SERVERS = ["https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"]
ROADS = "^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street)(_link)?$"
QUERY = """[out:json][timeout:280][maxsize:1000000000];
area["ISO3166-1"="{cc}"][admin_level=2]->.a;
node["highway"="speed_camera"](area.a)->.c;
rel["type"="enforcement"]["enforcement"~"maxspeed|average_speed"](area.a)->.r;
.c out;
.r out;
node(r.r)->.m;
.m out skel;
node(r.r:"device")->.d;
(way(around.c:25)[highway~"{roads}"];way(around.d:25)[highway~"{roads}"];);
out tags geom;
"""
WAY_NEAR = 25.0
SAME_SPOT = 40.0
# State lists are placed less exactly: some French points are rounded to 100 m.
OFFICIAL_NEAR = 60.0
OFFICIAL_SAME = 300.0
# A truck does not go above 90 km/h: a camera under a higher limit is left out (31 Dec, the user). GB signs are in mph.
TOP = {"GB": 55}


def for_truck(limit, cc):
    return limit <= TOP.get(cc, 90)


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def fetch(cc):
    return ask(QUERY.format(cc=cc, roads=ROADS), cc)


def ask(query, cc):
    body = urllib.parse.urlencode({"data": query}).encode()
    for attempt in range(6):
        server = SERVERS[attempt % len(SERVERS)]
        try:
            req = urllib.request.Request(server, body, {"User-Agent": "tachox-radars/1.0"})
            with urllib.request.urlopen(req, timeout=300) as r:
                data = json.load(r)
            # Overpass reports a timeout or lack of memory as a remark with a partial answer.
            if data.get("remark"):
                raise ValueError(data["remark"][:120])
            return data["elements"]
        except Exception as e:  # noqa: BLE001 - any failure means another try, then the old file stays
            log(f"  {cc}: {server.split('/')[2]}: {e}")
            time.sleep(15 * (attempt + 1))
    return None


def number(value, cc):
    """The figure on the sign. "PL:urban" and the like are not figures and stay unknown."""
    m = re.fullmatch(r"\s*(\d{1,3})\s*(mph|km/h|kmh)?\s*", value or "")
    if not m:
        return 0
    n = int(m.group(1))
    if cc == "GB" and m.group(2) != "mph":
        return 0
    if cc != "GB" and m.group(2) == "mph":
        return 0
    return n if 5 <= n <= 130 else 0


def limit_of(tags, cc):
    return number(tags.get("maxspeed:hgv"), cc) or number(tags.get("maxspeed"), cc)


def course(a, b):
    la, lb = math.radians(a[0]), math.radians(b[0])
    d = math.radians(b[1] - a[1])
    y = math.sin(d) * math.cos(lb)
    x = math.cos(la) * math.sin(lb) - math.sin(la) * math.cos(lb) * math.cos(d)
    return math.degrees(math.atan2(y, x)) % 360


def turn(a, b):
    return abs((a - b + 180) % 360 - 180)


def flat(p, q):
    """q relative to p, metres east and north."""
    return ((q[1] - p[1]) * 111320 * math.cos(math.radians(p[0])), (q[0] - p[0]) * 110540)


def metres(p, q):
    return math.hypot(*flat(p, q))


def segments(way):
    g = [(p["lat"], p["lon"]) for p in way["geometry"]]
    return zip(g, g[1:])


def near_ways(p, grid, ways, reach=WAY_NEAR):
    """(distance, course of the way there, way) of every way within reach, nearest first."""
    found = {}
    cy, cx = int(p[0] * 200), int(p[1] * 200)
    for key in ((cy + i, cx + j) for i in (-1, 0, 1) for j in (-1, 0, 1)):
        for wid, a, b in grid.get(key, ()):
            ax, ay = flat(p, a)
            bx, by = flat(p, b)
            dx, dy = bx - ax, by - ay
            n = dx * dx + dy * dy
            t = 0 if n == 0 else max(0, min(1, -(ax * dx + ay * dy) / n))
            d = math.hypot(ax + t * dx, ay + t * dy)
            if d <= reach and (wid not in found or d < found[wid][0]):
                found[wid] = (d, course(a, b), ways[wid])
    return sorted(found.values(), key=lambda x: x[0])


def way_grid(ways):
    """Long segments are put into every cell they pass, so a camera in the middle of one is not missed."""
    grid = {}
    for w in ways.values():
        for a, b in segments(w):
            steps = max(1, int(metres(a, b) / 200))
            cells = {(int((a[0] + (b[0] - a[0]) * i / steps) * 200), int((a[1] + (b[1] - a[1]) * i / steps) * 200))
                     for i in range(steps + 1)}
            for c in cells:
                grid.setdefault(c, []).append((w["id"], a, b))
    return grid


def one_way(way):
    """1 along the way, -1 against it, 0 both."""
    t = way.get("tags", {})
    if t.get("oneway") == "-1":
        return -1
    if t.get("oneway") in ("yes", "1", "true") or t.get("junction") == "roundabout":
        return 1
    return 1 if t.get("highway") in ("motorway", "motorway_link") and t.get("oneway") != "no" else 0


def road_course(near):
    """The direction of travel on a one-way road; None where another road as near runs another way."""
    if not near:
        return None
    d, c, w = near[0]
    way = one_way(w)
    if way == 0:
        return None
    c = c if way == 1 else (c + 180) % 360
    for d2, c2, w2 in near[1:]:
        if d2 - d > 8:
            break
        way2 = one_way(w2)
        if way2 == 0 or turn(c, c2 if way2 == 1 else c2 + 180) > 45:
            return None
    return c


def road_limit(near, cc, c):
    """The limit of the road the camera stands at: the nearest one, and only if all as near agree."""
    limits = set()
    for d, wc, w in near:
        if d - near[0][0] > 8:
            break
        t = w.get("tags", {})
        way = one_way(w)
        if c is not None and way != 0 and turn(c, wc if way == 1 else wc + 180) > 60:
            continue
        if way == 0 and c is not None:
            side = "forward" if turn(c, wc) < 90 else "backward"
            n = number(t.get(f"maxspeed:hgv:{side}"), cc) or number(t.get("maxspeed:hgv"), cc) \
                or number(t.get(f"maxspeed:{side}"), cc) or number(t.get("maxspeed"), cc)
        else:
            n = limit_of(t, cc)
        limits.add(n)
    return limits.pop() if len(limits) == 1 else 0


def cameras(elements, cc):
    nodes, tagged, rels, ways = {}, {}, [], {}
    for e in elements:
        if e["type"] == "node":
            nodes[e["id"]] = (e["lat"], e["lon"])
            if e.get("tags", {}).get("highway") == "speed_camera":
                tagged[e["id"]] = e["tags"]
        elif e["type"] == "relation":
            rels.append(e)
        elif e["type"] == "way" and len(e.get("geometry", [])) > 1:
            ways[e["id"]] = e
    grid = way_grid(ways)
    out, in_relation = [], set()

    def add(p, limit, c, kind):
        if not in_europe(*p):
            return
        near = near_ways(p, grid, ways)
        if c is None:
            c = road_course(near)
        elif near:
            # From-to runs over the whole approach; the road at the camera is the truer direction.
            best = min((x for x in ((wc + k) % 360 for d, wc, _ in near[:3] for k in (0, 180))), key=lambda x: turn(x, c))
            if turn(best, c) <= 45:
                c = best
        out.append([p, limit or road_limit(near, cc, c), c, kind])

    for r in rels:
        roles = {}
        for m in r["members"]:
            if m["type"] == "node" and m["ref"] in nodes:
                roles.setdefault(m["role"], []).append(m["ref"])
        devices = roles.get("device", [])
        start, end = (roles.get("from") or [None])[0], (roles.get("to") or roles.get("force") or [None])[0]
        average = r["tags"].get("enforcement") == "average_speed"
        c = None
        if start and end and metres(nodes[start], nodes[end]) > 5:
            c = course(nodes[start], nodes[end])
        limit = limit_of(r["tags"], cc)
        if average:
            # A section is announced where it begins, not at each of its cameras.
            if start:
                add(nodes[start], limit or next((limit_of(tagged[d], cc) for d in devices if d in tagged), 0),
                    None if end and metres(nodes[start], nodes[end]) > 1500 else c, 1)
                in_relation.update(devices)
            continue
        for d in devices:
            in_relation.add(d)
            dc = c
            if dc is None and start and metres(nodes[start], nodes[d]) > 15:
                dc = course(nodes[start], nodes[d])
            add(nodes[d], limit or limit_of(tagged.get(d, {}), cc), dc, 0)
    for i, tags in tagged.items():
        if i not in in_relation and not tags.get("disused:highway"):
            add(nodes[i], limit_of(tags, cc), None, 0)
    return out


def merged(cams):
    """Several devices at one spot looking the same way are one camera; the lower limit is kept."""
    done, grid = [], {}
    for p, limit, c, kind in sorted(cams, key=lambda x: (x[2] is None, x[3], x[0], x[1])):
        key = (int(p[0] * 1000), int(p[1] * 1000))
        same = None
        for q in (q for i in (-1, 0, 1) for j in (-1, 0, 1) for q in grid.get((key[0] + i, key[1] + j), ())):
            if metres(p, q[0]) <= SAME_SPOT and (c is None or q[2] is None or turn(c, q[2]) <= 45):
                same = q
                break
        if same:
            same[1] = min(x for x in (same[1], limit) if x) if same[1] or limit else 0
        else:
            item = [p, limit, c, kind]
            done.append(item)
            grid.setdefault(key, []).append(item)
    return sorted([round(p[0] * 1e5), round(p[1] * 1e5), n, -1 if c is None else round(c) % 360, k]
                  for p, n, c, k in done)


def get(url, headers=None):
    req = urllib.request.Request(url, headers={"User-Agent": "tachox-radars/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def newest_csv(resources):
    """The latest CSV among the files of a dataset (both portals run the same kind of list)."""
    files = [r for r in resources if r["url"].lower().endswith(".csv")]
    return max(files, key=lambda r: r.get("last_modified") or "")["url"]


def official_no():
    """Norwegian Public Roads Administration, NVDB, object 162 "ATK-punkt" (licence NLOD). It has no limits."""
    url = ("https://nvdbapiles.atlas.vegvesen.no/vegobjekter/api/v4/vegobjekter/162"
           "?inkluder=geometri&srid=4326&antall=1000")
    out, seen = [], set()
    while url and url not in seen:
        seen.add(url)
        page = json.loads(get(url, {"X-Client": "tachox-radars", "Accept": "application/json"}))
        for o in page["objekter"]:
            m = re.match(r"POINT(?: Z)? ?\((-?[\d.]+) (-?[\d.]+)", o.get("geometri", {}).get("wkt", ""))
            if m:
                out.append([float(m.group(1)), float(m.group(2)), 0, 0])
        url = (page.get("metadata", {}).get("neste") or {}).get("href") if page["objekter"] else None
    return out


def official_fr():
    """Ministry of the Interior, "Liste des radars fixes en France" (Licence Ouverte 2.0), once a year."""
    meta = json.loads(get("https://www.data.gouv.fr/api/1/datasets/liste-des-radars-fixes-en-france/"))
    rows = csv.reader(io.StringIO(get(newest_csv(meta["resources"])).decode("latin-1")), delimiter=";")
    head = [h.strip() for h in next(rows)]
    kind, limit, lat, lon = (head.index(h) for h in ("Type de radar", "VMA", "Latitude", "Longitude"))
    out = []
    for r in rows:
        # ETFR red lights and ETPN level crossings do not measure the speed.
        if len(r) != len(head) or r[kind] in ("ETFR", "ETPN"):
            continue
        out.append([float(r[lat].replace(",", ".")), float(r[lon].replace(",", ".")), number(r[limit], "FR"),
                    1 if r[kind] == "ETVM" else 0])
    return out


def official_ua():
    """National Police of Ukraine, "Location of cameras of automatic fixation of speed" (CC BY). It has no limits."""
    meta = json.loads(get("https://data.gov.ua/api/3/action/package_show?id=b7b6349c-d109-45e7-af37-b73310f73cf5"))
    out = []
    for r in csv.DictReader(io.StringIO(get(newest_csv(meta["result"]["resources"])).decode("utf-8-sig"))):
        try:
            if r["isSpeedRecognition"].strip().upper() == "TRUE":
                out.append([float(r["lat"].replace(",", ".")), float(r["lon"].replace(",", ".")), 0, 0])
        except ValueError:
            continue
    return out


OFFICIAL = {"NO": official_no, "FR": official_fr, "UA": official_ua}


def official(folder, cc):
    """[[lat, lon, limit, kind], ...] of the state, or the last good list."""
    path = os.path.join(folder, "official", f"{cc}.json")
    try:
        old = json.load(open(path))["cams"]
    except (OSError, ValueError, KeyError):
        old = None
    try:
        # Overseas France and slips of the pen (0, 0) fall out here.
        new = sorted([round(p[0], 5), round(p[1], 5), p[2], p[3]] for p in OFFICIAL[cc]() if in_europe(p[0], p[1]))
        if len(new) < 100 or (old and len(new) < 0.85 * len(old)):
            raise ValueError(f"{len(new)} cameras against {len(old or [])}")
    except Exception as e:  # noqa: BLE001 - whatever broke, the last good list stays
        log(f"  {cc}: state list: {type(e).__name__}: {e}")
        return old
    if new != old:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write('{"cams":[\n' + ",\n".join(json.dumps(c, separators=(",", ":")) for c in new) + "\n]}\n")
    return new


def roads_at(points, cc):
    """The roads around these points; None when the map did not answer."""
    ways = {}
    for i in range(0, len(points), 150):
        around = "".join(f"way(around:{OFFICIAL_NEAR:.0f},{p[0]},{p[1]})[highway~\"{ROADS}\"];" for p in points[i:i + 150])
        elements = ask(f"[out:json][timeout:280];({around});out tags geom;", cc)
        if elements is None:
            return None
        ways.update({e["id"]: e for e in elements if e["type"] == "way" and len(e.get("geometry", [])) > 1})
        time.sleep(5)
    return ways


def with_official(cams, points, cc):
    """The cameras of the map and those of the state that it does not have; None when the roads could not be fetched."""
    grid = {}
    for c in cams:
        grid.setdefault((int(c[0][0] * 100), int(c[0][1] * 100)), []).append(c)
    # The French ETD tells trucks from cars and is listed under the truck's limit, 90 on a motorway where the map says 130:
    # a camera of the map that is left out for its high limit must not hide it.
    missing = [p for p in points if (not p[2] or for_truck(p[2], cc)) and not any(
        metres(p, q[0]) <= OFFICIAL_SAME and (not p[2] or for_truck(q[1], cc)) for i in (-1, 0, 1) for j in (-1, 0, 1)
        for q in grid.get((int(p[0] * 100) + i, int(p[1] * 100) + j), ()))]
    if not missing:
        return cams
    ways = roads_at(missing, cc)
    if ways is None:
        return None
    roads, out = way_grid(ways), list(cams)
    for p in missing:
        near = near_ways(p, roads, ways, OFFICIAL_NEAR)
        c = road_course(near)
        out.append([(p[0], p[1]), p[2] or road_limit(near, cc, c), c, p[3]])
    log(f"  {cc}: {len(missing)} of {len(points)} cameras of the state are not on the map: added")
    return out


def write(folder, cc, cams):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, f"{cc}.json"), "w") as f:
        f.write('{"v":1,"cc":"%s","cams":[\n' % cc)
        f.write(",\n".join(json.dumps(c, separators=(",", ":")) for c in cams))
        f.write("\n]}\n")


def load(folder, cc):
    try:
        with open(os.path.join(folder, f"{cc}.json")) as f:
            return json.load(f)["cams"]
    except (OSError, ValueError, KeyError):
        return None


SOURCE = ("© OpenStreetMap contributors, ODbL 1.0. NO also: Statens vegvesen, NVDB, NLOD. FR also: Ministère de l'Intérieur, "
          "data.gouv.fr, Licence Ouverte 2.0. UA also: National Police of Ukraine, data.gov.ua, CC BY.")


def write_index(folder):
    """What the app reads first: which file changed (hash) and which are near (box)."""
    files = {}
    for cc in COUNTRIES:
        cams = load(folder, cc)
        if not cams:
            continue
        with open(os.path.join(folder, f"{cc}.json"), "rb") as f:
            digest = hashlib.sha256(f.read()).hexdigest()[:16]
        lats, lons = [c[0] for c in cams], [c[1] for c in cams]
        files[cc] = {"hash": digest, "count": len(cams), "box": [min(lats), min(lons), max(lats), max(lons)]}
    with open(os.path.join(folder, "index.json"), "w") as f:
        json.dump({"v": 1, "source": SOURCE, "files": files}, f, indent=1, ensure_ascii=False)
        f.write("\n")


def in_europe(lat, lon):
    """Overseas parts of France and others are left out; the Canaries stay."""
    return 27 <= lat <= 72 and -25 <= lon <= 45


def valid(cams):
    return all(isinstance(c, list) and len(c) == 5 and in_europe(c[0] / 1e5, c[1] / 1e5)
               and (c[2] == 0 or 5 <= c[2] <= 130) and -1 <= c[3] < 360 and c[4] in (0, 1) for c in cams)


def build(folder, only):
    raw = os.environ.get("RADARS_RAW")
    failed = []
    for cc in only or COUNTRIES:
        cache = raw and os.path.join(raw, f"{cc}.json")
        if cache and os.path.exists(cache):
            elements = json.load(open(cache))
        else:
            elements = fetch(cc)
            if cache and elements is not None:
                json.dump(elements, open(cache, "w"))
            time.sleep(5)
        if elements is None:
            failed.append(cc)
            continue
        found = cameras(elements, cc)
        if cc in OFFICIAL:
            points = official(folder, cc)
            found = with_official(found, points, cc) if points else found
            if found is None:
                failed.append(cc)
                continue
        cams, old = [c for c in merged(found) if for_truck(c[2], cc)], load(folder, cc)
        # A bad day on the map or a cut answer must not take a country's cameras away.
        if not valid(cams) or (old and len(old) >= 20 and len(cams) < 0.85 * len(old)):
            log(f"{cc}: {len(cams)} cameras against {len(old or [])}: old file kept")
            failed.append(cc)
            continue
        if cams:
            write(folder, cc, cams)
        n = len(cams) or 1
        print(f"{cc} {len(cams):6} limit {sum(1 for c in cams if c[2]) * 100 // n:3}% course "
              f"{sum(1 for c in cams if c[3] >= 0) * 100 // n:3}% sections {sum(c[4] for c in cams)}", flush=True)
    write_index(folder)
    if failed:
        log("kept as they were:", " ".join(failed))


def check(folder, old_folder):
    index = json.load(open(os.path.join(folder, "index.json")))["files"]
    old = {cc: load(old_folder, cc) for cc in COUNTRIES}
    for cc, cams in old.items():
        if cams and cc not in index:
            sys.exit(f"{cc} is gone")
    for cc in index:
        cams = load(folder, cc)
        if cams is None or not valid(cams) or not all(for_truck(c[2], cc) for c in cams):
            sys.exit(f"{cc}: broken file")
    total, before = sum(f["count"] for f in index.values()), sum(len(c) for c in old.values() if c)
    if total < 0.95 * before:
        sys.exit(f"{total} cameras against {before}")
    print(f"ok, {total} cameras in {len(index)} countries, before {before}")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "build":
        build(sys.argv[2], sys.argv[3:])
    elif len(sys.argv) == 4 and sys.argv[1] == "check":
        check(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
