#!/usr/bin/env python3
"""Fines for driving and rest time (fines.json): the Pro app downloads it when a driver taps a violation.

  fines.py check NEW OLD    refuse a file that is broken, loses a country or kind, or changes a sum without a source
"""
import json, sys
from datetime import date, timedelta
from urllib.parse import urlparse

COUNTRIES = set("AT BE BG CH CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL NO PL PT RO SE SI SK".split())
CURRENCY = {"CH": "CHF", "CZ": "CZK", "DK": "DKK", "HU": "HUF", "NO": "NOK", "PL": "PLN", "RO": "RON", "SE": "SEK"}
KINDS = {"day9", "day10", "week", "two", "brk", "rest11", "rest9", "restCrew", "wrest45", "six", "comp"}
# Where a law or an official copy of it is published; the Commission collects the notices of all countries.
COMMON = ("europa.eu",)
OFFICIAL = {
    "AT": ("ris.bka.gv.at",), "BE": ("ejustice.just.fgov.be",), "BG": ("sars.gov.bg", "rta.government.bg", "dv.parliament.bg"),
    "CH": ("ag.ch", "fedlex.admin.ch", "admin.ch"), "CY": ("cylaw.org",), "CZ": ("zakonyprolidi.cz", "e-sbirka.cz"),
    "DE": ("balm.bund.de", "lasi-info.com", "gesetze-im-internet.de"), "DK": ("retsinformation.dk",), "EE": ("riigiteataja.ee",),
    "ES": ("boe.es",), "FI": ("finlex.fi",), "FR": ("legifrance.gouv.fr",), "GR": ("et.gr",), "HR": ("narodne-novine.nn.hr",),
    "HU": ("njt.jog.gov.hu", "njt.hu"), "IE": ("irishstatutebook.ie",), "IT": ("normattiva.it", "gazzettaufficiale.it", "brocardi.it"),
    "LT": ("e-tar.lt", "kodeksai.lt"), "LU": ("legilux.public.lu",), "LV": ("likumi.lv",), "MT": ("legislation.mt",),
    "NL": ("officielebekendmakingen.nl", "overheid.nl"), "NO": ("lovdata.no",), "PL": ("sejm.gov.pl", "isap.sejm.gov.pl"),
    "PT": ("diariodarepublica.pt",), "RO": ("legislatie.just.ro", "untrr.ro"), "SE": ("riksdagen.se", "svenskforfattningssamling.se"),
    "SI": ("pisrs.si",), "SK": ("slov-lex.sk",),
}
FLAGS = {"either", "driverFree", "approx", "income", "abroad"}
NUMBERS = {"under", "min", "max", "cap", "pct", "pctMax", "of", "free", "round"}
MARKS = {"none", "unknown", "court", "warn", "atLeast", "noRest"}


def tier_problems(where, tiers):
    bad = []
    if not isinstance(tiers, list) or not tiers: return [f"{where}: no tiers"]
    last = 0
    for i, t in enumerate(tiers):
        at = f"{where}[{i}]"
        for k, v in t.items():
            if k in NUMBERS:
                if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0: bad.append(f"{at}: bad {k}")
            elif k in MARKS:
                if v is not True: bad.append(f"{at}: {k} must be true or absent")
            elif k == "per":
                if set(v) - {"every", "from", "min", "max"} or not {"every", "from", "min"} <= set(v) or v["every"] <= 0 \
                        or v.get("max", v["min"]) < v["min"]: bad.append(f"{at}: bad per")
            else: bad.append(f"{at}: unknown field {k}")
        if t.get("max", t.get("min", 0)) < t.get("min", 0): bad.append(f"{at}: max below min")
        if "pct" in t and "of" not in t: bad.append(f"{at}: percent of what?")
        if not ({"min", "pct"} & set(t) or {"none", "unknown", "court"} & set(t)): bad.append(f"{at}: says nothing")
        if i < len(tiers) - 1:
            if t.get("under", 0) <= last: bad.append(f"{at}: `under` must grow")
            last = t.get("under", 0)
        elif "under" in t: bad.append(f"{at}: the last tier must be open")
        if t.get("noRest") and i < len(tiers) - 1: bad.append(f"{at}: noRest only on the last tier")
    return bad


def problems(new, old):
    bad = []
    if new.get("version") != 1: bad.append("version must be 1")
    try:
        if date.fromisoformat(new["updated"]) > date.today() + timedelta(days=1): bad.append("updated is in the future")
    except Exception: bad.append("updated is not a date")
    if not isinstance(new.get("countries"), dict): return bad + ["no countries"]
    for code, was in old.get("countries", {}).items():
        now = new["countries"].get(code)
        if now is None: bad.append(f"{code}: country disappeared"); continue
        for side in ("driver", "firm"):
            for kind in was.get(side, {}):
                if kind not in now.get(side, {}): bad.append(f"{code}: {side} {kind} disappeared")
    for code, c in new["countries"].items():
        if code not in COUNTRIES: bad.append(f"{code}: no such country"); continue
        for k in c:
            if k not in {"cur", "checked", "src", "driver", "firm"} | FLAGS: bad.append(f"{code}: unknown field {k}")
        if c.get("cur") != CURRENCY.get(code, "EUR"): bad.append(f"{code}: currency {c.get('cur')}")
        try: date.fromisoformat(c["checked"])
        except Exception: bad.append(f"{code}: checked is not a date")
        src = c.get("src") or []
        if not src: bad.append(f"{code}: no source")
        for s in src:
            host = urlparse(s.get("url", "")).hostname or ""
            if not s.get("title") or not any(host == h or host.endswith("." + h) for h in COMMON + OFFICIAL.get(code, ())):
                bad.append(f"{code}: not an official source ({s.get('url')})")
        if not (c.get("driver") or c.get("firm")): bad.append(f"{code}: no sums")
        for side in ("driver", "firm"):
            for kind, tiers in c.get(side, {}).items():
                if kind not in KINDS: bad.append(f"{code}: unknown kind {kind}")
                else: bad += tier_problems(f"{code} {side} {kind}", tiers)
        was = old.get("countries", {}).get(code)
        if was and any(was.get(k) != c.get(k) for k in ("driver", "firm", *FLAGS)):
            if was["checked"] >= c.get("checked", ""): bad.append(f"{code}: sums changed, but `checked` did not")
            big = jump(was, c)
            if big: bad.append(f"{code}: {big} changed more than five times: a person must look")
    return bad


def jump(was, now):
    """A sum five times larger or smaller is more often a misread table than a new law."""
    for side in ("driver", "firm"):
        for kind, tiers in was.get(side, {}).items():
            new = now.get(side, {}).get(kind, [])
            a, b = (max((t.get("max", t.get("min", 0)) for t in x), default=0) for x in (tiers, new))
            if a and b and not 0.2 <= b / a <= 5: return f"{side} {kind}"
    return None


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "check": sys.exit(__doc__)
    found = problems(*(json.load(open(p, encoding="utf-8")) for p in sys.argv[2:]))
    print("\n".join(found) or "ok")
    sys.exit(bool(found))
