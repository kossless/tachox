#!/usr/bin/env python3
"""Truck ban feed (bans.json): the app downloads it every 12 hours.

  bans.py fill  FILE        drop windows long past, work out Romania (standing law) for this year and the next two
  bans.py check NEW OLD     refuse a file that is broken or that loses or changes data without an official source
"""
import json, re, sys
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

FMT = "%Y-%m-%d %H:%M"
# Countries whose ban rules the app knows: the feed only adds dates to them.
COUNTRIES = {"DE", "AT", "FR", "IT", "PL", "CZ", "SK", "HU", "SI", "CH", "LI", "LU", "HR", "ES", "GR", "RO", "BG"}
OFFICIAL = {
    "FR": ("legifrance.gouv.fr", "bison-fute.gouv.fr", "ecologie.gouv.fr", "securite-routiere.gouv.fr"),
    "IT": ("gazzettaufficiale.it", "mit.gov.it", "poliziadistato.it", "interno.gov.it"),
    "ES": ("boe.es", "dgt.es", "gencat.cat", "euskadi.eus", "trafikoa.eus", "navarra.es"),
    "GR": ("et.gr", "astynomia.gr", "yme.gov.gr", "diavgeia.gov.gr"),
    "RO": ("legislatie.just.ro", "cnadnr.ro", "cnair.ro", "gov.ro"),
    "BG": ("api.bg", "mrrb.bg", "dv.parliament.bg", "government.bg"),
}


def orthodox_easter(y):
    d = (19 * (y % 19) + 15) % 30
    e = (2 * (y % 4) + 4 * (y % 7) - d + 34) % 7
    n = d + e + 114
    return date(y, n // 31, n % 31 + 1) + timedelta(days=13)  # Julian to Gregorian, valid 1900-2099


def romania(year):
    """Order MT-MAI 1249/132/2018, annex 1 (as amended by 248/57/2022): all roads of the table together.
    Holidays: Labour Code art. 139(1). Free days declared by the government each year are not included."""
    def holidays(y):
        e = orthodox_easter(y)
        fixed = [(1, 1), (1, 2), (1, 6), (1, 7), (1, 24), (5, 1), (6, 1), (8, 15), (11, 30), (12, 1), (12, 25), (12, 26)]
        return {date(y, m, d) for m, d in fixed} | {e + timedelta(days=n) for n in (-2, 0, 1, 49, 50)}
    off = holidays(year) | holidays(year + 1)
    out, d = [], date(year, 1, 1)
    while d.year == year:
        season, summer, wd = 4 <= d.month <= 9, d.month in (7, 8), d.weekday()
        spans = []
        if d in off or (summer and wd in (4, 5, 6)):
            spans.append((6, 22))
        elif summer and wd == 0:
            spans.append((12, 22))
        elif d + timedelta(days=1) in off:
            spans.append((16 if season else 18, 22))
        out += [{"from": f"{d} {a:02}:00", "to": f"{d} {b:02}:00", "partial": True} for a, b in spans]
        d += timedelta(days=1)
    return out


def fill(path):
    feed = json.load(open(path, encoding="utf-8"))
    before = json.dumps(feed, sort_keys=True)
    today = date.today()
    ro = feed["countries"].setdefault("RO", {})
    ro["source"] = "Ordin MT-MAI 1249/132/2018, anexa 1; Codul muncii art. 139"
    ro["url"] = "https://legislatie.just.ro/"
    ro["known"] = f"{today.year + 2}-12-31"
    ro["windows"] = [w for y in range(today.year, today.year + 3) for w in romania(y)]
    keep = (today - timedelta(days=30)).isoformat()
    for c in feed["countries"].values():
        if "windows" in c:
            c["windows"] = sorted((w for w in c["windows"] if w["to"] >= keep), key=lambda w: (w["from"], w["to"]))
    if json.dumps(feed, sort_keys=True) != before:
        feed["updated"] = today.isoformat()
        save(path, feed)


def save(path, feed):
    # One window per line: a change is easy to read in the history.
    text = json.dumps(feed, ensure_ascii=False, indent=2)
    text = re.sub(r'\{\s+("from": "[^"]+"),\s+("to": "[^"]+")(?:,\s+("partial": \w+))?\s+\}',
                  lambda m: "{" + ", ".join(x for x in m.groups() if x) + "}", text)
    open(path, "w", encoding="utf-8").write(text + "\n")


def problems(new, old):
    bad = []
    if new.get("version") != 1: bad.append("version must be 1")
    try: date.fromisoformat(new["updated"])
    except Exception: bad.append("updated is not a date")
    if not isinstance(new.get("countries"), dict): return bad + ["no countries"]
    today = date.today()
    for code in old.get("countries", {}):
        if code not in new["countries"]: bad.append(f"{code}: country disappeared")
    for code, c in new["countries"].items():
        was = old.get("countries", {}).get(code, {})
        if code not in COUNTRIES: bad.append(f"{code}: the app has no such country"); continue
        for k in c:
            if k not in ("windows", "free", "holidays", "source", "url", "known"): bad.append(f"{code}: unknown field {k}")
        seen = set()
        for w in c.get("windows", []):
            try:
                a, b = datetime.strptime(w["from"], FMT), datetime.strptime(w["to"], FMT)
                if w["from"] != a.strftime(FMT) or w["to"] != b.strftime(FMT): raise ValueError
            except Exception: bad.append(f"{code}: bad window {w}"); continue
            if not timedelta(0) < b - a <= timedelta(hours=72): bad.append(f"{code}: wrong length {w}")
            if not today - timedelta(days=400) < a.date() < date(today.year + 3, 1, 1): bad.append(f"{code}: date out of range {w}")
            if set(w) - {"from", "to", "partial"} or not isinstance(w.get("partial", False), bool): bad.append(f"{code}: bad fields {w}")
            if (w["from"], w["to"]) in seen: bad.append(f"{code}: twice {w}")
            seen.add((w["from"], w["to"]))
        days = c.get("free", []) + [d for y, l in c.get("holidays", {}).items() for d in l]
        for d in days:
            try: date.fromisoformat(d)
            except Exception: bad.append(f"{code}: bad day {d}")
        for y, l in c.get("holidays", {}).items():
            if len(l) < 5 or any(not d.startswith(y + "-") for d in l): bad.append(f"{code}: holidays of {y} look wrong")
        if code == "RO": continue  # worked out by `fill`
        ahead = lambda x: {(w["from"], w["to"], w.get("partial", False)) for w in x.get("windows", []) if w["to"] >= f"{today + timedelta(days=1)}"}
        lost = ahead(was) - ahead(c)
        if len(lost) > max(2, len(ahead(was)) // 4): bad.append(f"{code}: {len(lost)} coming bans disappeared")
        if ahead(was) != ahead(c) or any(was.get(k) != c.get(k) for k in ("free", "holidays", "known")):
            host = urlparse(c.get("url", "")).hostname or ""
            if not c.get("source") or not any(host == h or host.endswith("." + h) for h in OFFICIAL.get(code, ())):
                bad.append(f"{code}: changed without an official source ({c.get('url')})")
            try: date.fromisoformat(c["known"])
            except Exception: bad.append(f"{code}: known (last day the source covers) is missing")
    return bad


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "fill":
        fill(sys.argv[2])
    elif len(sys.argv) == 4 and sys.argv[1] == "check":
        found = problems(*(json.load(open(p, encoding="utf-8")) for p in sys.argv[2:]))
        print("\n".join(found) or "ok")
        sys.exit(bool(found))
    else:
        sys.exit(__doc__)
