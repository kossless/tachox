#!/usr/bin/env python3
"""Builds the German, French, Spanish and Italian pages from the live English ones.

The English HTML is the source: change it, put the new sentence with its translations into
tools/west_texts.json, then run `python3 tools/add_languages.py` from the repo root. A sentence without a
translation stops the run. The Russian, Ukrainian, Polish and English texts are never touched; those pages
only get the extra languages in the menu. Safe to run again.
"""
import html, json, os, re, sys

sys.path.insert(0, os.path.dirname(__file__))
from seg import split

OLD = ["ru", "uk", "pl", "en"]
NEW = {"de": ("Deutsch", "Schritt"), "fr": ("Français", "Étape"), "es": ("Español", "Paso"), "it": ("Italiano", "Passo")}
PAGES = ["", "features/", "guide/", "pricing/", "faq/"]
DATA = json.load(open("tools/west_texts.json"))
TEXTS, SAME = DATA["texts"], set(DATA["same_in_every_language"])
missing = set()


def tr(l, s):
    """Translation of one piece, with its surrounding spaces kept."""
    core = s.strip()
    if not re.search(r"[A-Za-z]{2}", re.sub(r"<[^>]*>", "", core)) or core in SAME or core.startswith("https://"):
        return s
    m = re.fullmatch(r"Step (\d+)", core)
    if m:
        t = f"{NEW[l][1]} {m.group(1)}"
    else:
        row = TEXTS.get(core) or TEXTS.get(html.unescape(core))
        if not row:
            missing.add(core)
            return s
        t = row[l]
    return s.replace(core, t)


def translate(l, page):
    parts, back = split(page)
    out = []
    for p in parts:
        if p.startswith("<"):
            p = re.sub(r'\b(alt|aria-label|content|data-title)="([^"]*)"', lambda m: f'{m[1]}="{tr(l, m[2])}"', p)
            out.append(back(p))
        else:
            out.append(tr(l, back(p)))
    return "".join(out)


def to_lang(l, page):
    """Links, pictures and language codes of an English piece."""
    page = re.sub(r'((?:\.\./)+)en/', rf"\1{l}/", page)
    page = re.sub(r"€(\d+)\.(\d\d)", "\\1,\\2\u00a0€", page)
    page = page.replace("?l=en", f"?l={l}").replace("img/app/en-", f"img/app/{l}-").replace("img/og-en.jpg", f"img/og-{l}.jpg")
    return page.replace("https://tachox.eu/en/", f"https://tachox.eu/{l}/")


def menu(page, href):
    """Adds the new languages after English in the language list."""
    links = "".join(f'<a href="{href(l)}" lang="{l}" hreflang="{l}" data-lang="{l}" aria-current="false">{n[0]}</a>'
                    for l, n in NEW.items())
    page = re.sub(r'<a [^>]*data-lang="(?:de|fr|es|it)"[^>]*>[^<]*</a>', "", page)
    page, n = re.subn(r'(<a [^>]*data-lang="en"[^>]*>English</a>)', lambda m: m[1] + links, page)
    assert n == 1, n
    return page


def alternates(page, path):
    page = re.sub(r'<link rel="alternate" hreflang="(?:de|fr|es|it)"[^>]*>\n', "", page)
    add = "".join(f'<link rel="alternate" hreflang="{l}" href="https://tachox.eu/{l}/{path}">\n' for l in NEW)
    return page.replace('<link rel="alternate" hreflang="x-default"', add + '<link rel="alternate" hreflang="x-default"')


def read(f):
    return open(f, encoding="utf-8").read()


def write(f, s):
    os.makedirs(os.path.dirname(f) or ".", exist_ok=True)
    open(f, "w", encoding="utf-8").write(s)


result = {}
for path in PAGES:
    up = "../../" if path else "../"
    for l in OLD:
        f = f"{l}/{path}index.html"
        result[f] = alternates(menu(read(f), lambda x: f"{up}{x}/{path}"), path)
    en = result[f"en/{path}index.html"]
    head, rest = en.split("<link rel=\"alternate\"", 1)
    alt, rest = rest.split('hreflang="x-default"', 1)
    drop = re.search(r'<a [^>]*data-lang="ru".*?</div>', rest, re.S).group(0)
    for l in NEW:
        body = rest.replace(drop, "\x03")
        page = to_lang(l, translate(l, head)) + '<link rel="alternate"' + alt + 'hreflang="x-default"'
        first, tail = body.split(">", 1)  # x-default keeps pointing to English
        page += first + ">" + to_lang(l, translate(l, tail))
        own = drop.replace('aria-current="true"', 'aria-current="false"')
        own = re.sub(rf'(data-lang="{l}" aria-current=)"false"', r'\1"true"', own)
        page = page.replace("\x03", own).replace('<html lang="en">', f'<html lang="{l}">')
        result[f"{l}/{path}index.html"] = page.replace("montserrat-cyrillic.woff2", "montserrat-latin.woff2")

for name in ("privacy", "support"):
    f = f"{name}/index.html"
    page = read(f)
    page = re.sub(r'\n *<section class="lang" data-l="(?:de|fr|es|it)".*?</section>', "", page, flags=re.S)
    page = re.sub(r' data-(?:de|fr|es|it)="[^"]*"', "", page)
    en = re.search(r'\n *<section class="lang" data-l="en".*?</section>', page, re.S).group(0)
    add = "".join(to_lang(l, translate(l, en)).replace('data-l="en" lang="en"', f'data-l="{l}" lang="{l}"') for l in NEW)
    page = page.replace(en, en + add)
    page = re.sub(r' data-en="([^"]*)"',
                  lambda m: m[0] + "".join(f' data-{l}="{tr(l, m[1])}"' for l in NEW), page)
    result[f] = menu(page, lambda x: f"?l={x}")

if missing:
    sys.exit("No translation in tools/west_texts.json for:\n" + "\n".join(sorted(missing)))
for f, s in result.items():
    write(f, s)
print(len(result), "pages written")
