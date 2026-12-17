#!/usr/bin/env python3
"""Builds the TachoX site: python3 tools/build.py (from the repo root).

Writes index.html, 404.html, {ru,uk,pl,en}/…, privacy/, support/, sitemap.xml.
Texts live in tools/content.py; the privacy policy text in tools/privacy-sections.html.
"""
import html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from content import C, STORES  # noqa: E402

SITE = "https://tachox.eu"
LANGS = ["ru", "uk", "pl", "en"]
SHORT = {"ru": "RU", "uk": "UA", "pl": "PL", "en": "EN"}
LANG_NAMES = {"ru": "Русский", "uk": "Українська", "pl": "Polski", "en": "English"}
PAGES = ["", "features", "guide", "pricing", "faq"]
V = "8"  # bump to refresh cached css/js

E = html.escape

ICONS = {
    "bluetooth": '<path d="M7 7l10 10-5 4V3l5 4L7 17"/>',
    "auto": '<path d="M13 3L5 14h6l-1 7 8-11h-6l1-7z"/>',
    "card": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M7 15h4M3 10h18"/>',
    "law": '<path d="M12 4v16M5 20h14M6 8h12M6 8l-3 6a3 3 0 006 0L6 8zM18 8l-3 6a3 3 0 006 0l-3-6z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "voice": '<path d="M4 10v4h4l5 4V6L8 10H4z"/><path d="M16.5 8.5a5 5 0 010 7M19 6a8.5 8.5 0 010 12"/>',
    "shield": '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6l8-3z"/><path d="M9 12l2 2 4-4"/>',
    "ban": '<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/>',
    "gps": '<path d="M12 21s-7-6.1-7-11.5A7 7 0 0119 9.5C19 14.9 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "ferry": '<path d="M3 17c1.5 1.3 3 1.3 4.5 0s3-1.3 4.5 0 3 1.3 4.5 0 3-1.3 4.5 0"/><path d="M5 14l1.5-5h11L19 14M9 9V6h6v3"/>',
    "crew": '<circle cx="9" cy="8" r="3.2"/><path d="M3 19c.7-3.4 3-5 6-5s5.3 1.6 6 5"/><circle cx="17" cy="9" r="2.6"/><path d="M16.5 14c2.4 0 4 1.4 4.5 4"/>',
    "route": '<circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="6" r="2.2"/><path d="M8 18h7.5a3.5 3.5 0 000-7h-7a3.5 3.5 0 010-7H16"/>',
    "report": '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5M10 13h6M10 17h6"/>',
    "notes": '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "cloud": '<path d="M7 18a4.5 4.5 0 01-.6-9A6 6 0 0118 9.5a4.3 4.3 0 01-.5 8.5H7z"/>',
    "phone": '<rect x="7" y="2.5" width="10" height="19" rx="2.5"/><path d="M10.5 18.5h3"/>',
    "alert": '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.5"/>',
    "work": '<path d="M14.5 6.5l3 3M4 20l7-7M13 4l7 7-3 3-7-7z"/>',
    "apple": '<path fill="currentColor" stroke="none" d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701"/>',
    "play": '<path fill="currentColor" stroke="none" d="M3.6 1.8 13.5 12 3.6 22.2c-.4-.2-.6-.6-.6-1.1V2.9c0-.5.2-.9.6-1.1zM14.6 13.1l2.6 2.6-11.4 6.5 8.8-9.1zM18.4 9.4l2.6 1.5c.8.5.8 1.7 0 2.2l-2.6 1.5-2.8-2.6 2.8-2.6zM5.8 1.8l11.4 6.5-2.6 2.6-8.8-9.1z"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2.5"/><path d="M4 7l8 6 8-6"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "screen": '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
}


def icon(name, cls=""):
    return (f'<svg{(" class=" + chr(34) + cls + chr(34)) if cls else ""} viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def page_url(lang, page):
    return f"{lang}/" + (f"{page}/" if page else "")


def rel(depth):
    return "../" * depth


def store_badges(c, pre):
    out = []
    for key, ic in (("apple", "apple"), ("google", "play")):
        name = "App Store" if key == "apple" else "Google Play"
        url = STORES.get(key)
        if url:
            out.append(f'<a class="store" href="{E(url)}">{icon(ic)}<span><small>{E(c["c"]["get_on"])}</small><b>{name}</b></span></a>')
        else:
            out.append(f'<span class="store soon">{icon(ic)}<span><small>{E(c["c"]["soon_on"])}</small><b>{name}</b></span></span>')
    return '<div class="stores">' + "".join(out) + "</div>"


def device(pre, lang, n, alt, cls="", eager=False):
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<div class="device {cls}"><img src="{pre}img/app/{lang}-{n}.webp?v={V}" width="600" height="1304" {load} '
            f'decoding="async" alt="{E(alt)}"></div>')


def nav_items(c, lang, pre):
    cc = c["c"]
    return [
        ("features", cc["nav_features"], f"{pre}{lang}/features/"),
        ("guide", cc["nav_guide"], f"{pre}{lang}/guide/"),
        ("pricing", cc["nav_pricing"], f"{pre}{lang}/pricing/"),
        ("faq", cc["nav_faq"], f"{pre}{lang}/faq/"),
        ("support", cc["nav_support"], f"{pre}support/?l={lang}"),
    ]


def header(c, lang, pre, current, lang_links, dyn=False):
    """dyn: privacy/support pages, where links follow the language chosen in the page."""
    cc = c["c"]
    items = nav_items(c, lang, pre)

    def link(key, label, href, cls=""):
        cur = ' aria-current="page"' if key == current else ""
        extra = ""
        if dyn:
            tmpl = href.replace(f"/{lang}/", "/{l}/").replace(f"?l={lang}", "?l={l}")
            extra = f' data-i18n-href="{tmpl}" data-i18n' + "".join(
                f' data-{l}="{E(C[l]["c"]["nav_" + key])}"' for l in LANGS)
        return f'<a href="{href}"{cur}{extra}>{E(label)}</a>'

    nav = "".join(link(*i) for i in items)
    langs = "".join(
        f'<a href="{href}" lang="{l}" hreflang="{l}" data-lang="{l}" aria-current="{"true" if l == lang else "false"}">{LANG_NAMES[l]}</a>'
        for l, href in lang_links)
    home = f"{pre}{lang}/"
    home_attr = f' data-i18n-href="{pre}{{l}}/"' if dyn else ""
    menu_label = E(cc["menu"])
    return f'''<a class="skip" href="#main">{E(cc["skip"])}</a>
<header class="site-header">
  <div class="shell header-row">
    <a class="brand" href="{home}"{home_attr} aria-label="TachoX"><img src="{pre}img/icon-192.png" width="36" height="36" alt=""><span>Tacho<span class="x">X</span></span></a>
    <nav class="nav" aria-label="{E(cc["nav_label"])}">{nav}</nav>
    <div class="header-tools">
      <details class="drop"><summary aria-label="{E(cc["lang_label"])}">{icon("globe")}<span data-current-lang>{SHORT[lang]}</span></summary>
        <div class="drop-panel">{langs}</div></details>
      <details class="drop menu"><summary aria-label="{menu_label}">{icon("menu")}<span>{menu_label}</span></summary>
        <div class="drop-panel menu-panel">{nav}</div></details>
    </div>
  </div>
</header>'''


def footer(c, lang, pre, dyn=False):
    cc = c["c"]

    def a(key, label, href):
        extra = ""
        if dyn:
            tmpl = href.replace(f"/{lang}/", "/{l}/").replace(f"?l={lang}", "?l={l}")
            extra = f' data-i18n-href="{tmpl}" data-i18n' + "".join(
                f' data-{l}="{E(C[l]["c"]["nav_" + key])}"' for l in LANGS)
        return f'<li><a href="{href}"{extra}>{E(label)}</a></li>'

    app = "".join(a(k, cc["nav_" + k], u) for k, u in (
        ("home", f"{pre}{lang}/"), ("features", f"{pre}{lang}/features/"), ("pricing", f"{pre}{lang}/pricing/")))
    help_ = "".join(a(k, cc["nav_" + k], u) for k, u in (
        ("guide", f"{pre}{lang}/guide/"), ("faq", f"{pre}{lang}/faq/"), ("support", f"{pre}support/?l={lang}"),
        ("privacy", f"{pre}privacy/?l={lang}")))

    def t(key):
        if not dyn:
            return E(cc[key])
        return E(cc[key])

    def dyn_text(key, tag="p", cls=""):
        attrs = "".join(f' data-{l}="{E(C[l]["c"][key])}"' for l in LANGS) if dyn else ""
        di = " data-i18n" if dyn else ""
        cl = f' class="{cls}"' if cls else ""
        return f'<{tag}{cl}{di}{attrs}>{E(cc[key])}</{tag}>'

    return f'''<footer class="footer">
  <div class="shell">
    <div class="foot-grid">
      <div><a class="brand" href="{pre}{lang}/"><img src="{pre}img/icon-192.png" width="36" height="36" alt=""><span>Tacho<span class="x">X</span></span></a>
        {dyn_text("disclaimer", "p", "disclaimer")}</div>
      <div>{dyn_text("foot_app", "h4")}<ul class="foot-links">{app}</ul></div>
      <div>{dyn_text("foot_help", "h4")}<ul class="foot-links">{help_}</ul></div>
    </div>
    <div class="copy"><span>© 2026 {E(cc["developer"])}</span><a href="mailto:tachox.app@gmail.com" style="color:inherit">tachox.app@gmail.com</a></div>
  </div>
</footer>'''


def head(lang, title, desc, pre, canonical, alternates, og_image=True):
    alt = "".join(f'\n<link rel="alternate" hreflang="{l}" href="{SITE}/{u}">' for l, u in alternates)
    if alternates:
        alt += f'\n<link rel="alternate" hreflang="x-default" href="{SITE}/{alternates[-1][1]}">'
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="theme-color" content="#f6f2e9" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b111b" media="(prefers-color-scheme: dark)">
<meta name="format-detection" content="telephone=no">
<link rel="canonical" href="{SITE}/{canonical}">{alt}
<meta property="og:type" content="website">
<meta property="og:site_name" content="TachoX">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{SITE}/{canonical}">
<meta property="og:image" content="{SITE}/img/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="{pre}img/favicon-64.png">
<link rel="apple-touch-icon" href="{pre}img/icon-192.png">
<link rel="preload" href="{pre}assets/fonts/manrope-cyrillic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{pre}assets/site.css?v={V}">
<script src="{pre}assets/site.js?v={V}" defer></script>
</head>
<body>
'''


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)


def fill(s, pre, lang):
    """Inline markup helpers in content: [[path:…]] and {pre}/{lang} links."""
    s = re.sub(r"\[\[(.+?)\]\]", lambda m: f'<span class="path">{m.group(1)}</span>', s)
    return s.replace("{pre}", pre).replace("{lang}", lang)


# ---------- pages ----------

def home(c, lang, pre):
    h = c["home"]
    why = "".join(
        f'<article class="card" data-reveal><div class="icon">{icon(i)}</div><h3>{E(t)}</h3><p>{fill(p, pre, lang)}</p></article>'
        for i, t, p in h["why"])
    shows = []
    for k, s in enumerate(h["show"]):
        if s["img"] == "08":
            media = f'<img class="report-shot" src="{pre}img/app/{lang}-08.webp?v={V}" width="1000" height="756" loading="lazy" decoding="async" alt="{E(s["alt"])}">'
        else:
            media = device(pre, lang, s["img"], s["alt"])
        ticks = "".join(f"<li>{fill(t, pre, lang)}</li>" for t in s["ticks"])
        shows.append(f'''<div class="show{' flip' if k % 2 else ''}" data-reveal>
  <div class="show-media">{media}</div>
  <div><span class="kicker">{E(s["kicker"])}</span><h3>{E(s["h"])}</h3><p>{fill(s["p"], pre, lang)}</p><ul class="ticks">{ticks}</ul></div>
</div>''')
    steps = "".join(f'<article class="card step" data-reveal><h3>{E(t)}</h3><p>{fill(p, pre, lang)}</p></article>'
                    for t, p in h["start_steps"])
    facts = "".join(f"<span>{E(f)}</span>" for f in h["facts"])
    return f'''<main id="main">
<section class="hero">
  <div class="hero-photo" aria-hidden="true"></div>
  <div class="shell hero-grid">
    <div class="hero-copy">
      <span class="eyebrow">{E(h["eyebrow"])}</span>
      <h1>{h["h1"]}</h1>
      <p class="lead">{E(h["lead"])}</p>
      <div class="hero-actions">
        <a class="btn btn-primary" href="{pre}{lang}/guide/">{E(h["cta_guide"])}{icon("arrow")}</a>
        <a class="btn btn-ghost" href="{pre}{lang}/features/">{E(h["cta_features"])}</a>
      </div>
      {store_badges(c, pre)}
      <p class="hero-note">{E(h["note"])}</p>
    </div>
    <div class="hero-phone">{device(pre, lang, "01", h["hero_alt"], eager=True)}</div>
  </div>
</section>
<div class="hero-tail"></div>
<div class="shell"><div class="facts">{facts}</div></div>

<section class="section">
  <div class="shell">
    <div class="head center"><span class="kicker">{E(h["why_k"])}</span><h2>{E(h["why_h"])}</h2><p>{E(h["why_p"])}</p></div>
    <div class="grid grid-3">{why}</div>
  </div>
</section>

<section class="section section-alt">
  <div class="shell">
    <div class="head"><span class="kicker">{E(h["show_k"])}</span><h2>{E(h["show_h"])}</h2></div>
    {"".join(shows)}
  </div>
</section>

<section class="section">
  <div class="shell">
    <div class="head center"><span class="kicker">{E(h["start_k"])}</span><h2>{E(h["start_h"])}</h2><p>{E(h["start_p"])}</p></div>
    <div class="steps">{steps}</div>
    <p style="text-align:center;margin-top:28px"><a class="btn btn-line" href="{pre}{lang}/guide/">{E(h["start_cta"])}{icon("arrow")}</a></p>
  </div>
</section>

<section class="shell">
  <div class="band" data-reveal>
    <div><h2>{E(h["price_h"])}</h2><p style="margin-top:12px">{E(h["price_p"])}</p></div>
    <div class="row"><a class="btn btn-primary" href="{pre}{lang}/pricing/">{E(h["price_cta"])}{icon("arrow")}</a><a class="btn btn-ghost" href="{pre}{lang}/faq/">{E(c["c"]["nav_faq"])}</a></div>
  </div>
</section>
</main>'''


def features(c, lang, pre):
    f = c["features"]
    toc = "".join(f'<a href="#{g["id"]}">{E(g["short"])}</a>' for g in f["groups"])
    groups = []
    for g in f["groups"]:
        tag = ""
        if g.get("tag") == "pro":
            tag = '<span class="tag">Pro</span>'
        elif g.get("tag") == "free":
            tag = f'<span class="tag free">{E(c["c"]["free"])}</span>'
        items = "".join(f"<li><b>{E(b)}</b><span>{fill(s, pre, lang)}</span></li>" for b, s in g["items"])
        groups.append(f'''<section class="fgroup" id="{g["id"]}">
  <div class="fgroup-head"><div class="icon">{icon(g["icon"])}</div><div><h2>{E(g["h"])}{tag}</h2><p>{fill(g["p"], pre, lang)}</p></div></div>
  <ul class="flist">{items}</ul>
</section>''')
    return f'''<main id="main">
<section class="page-hero"><div class="shell"><span class="kicker">{E(f["kicker"])}</span><h1>{E(f["h1"])}</h1><p>{E(f["lead"])}</p></div></section>
<div class="shell">
  <nav class="toc" aria-label="{E(f["toc_label"])}">{toc}</nav>
  {"".join(groups)}
  <p class="fine" style="margin-top:8px">{fill(f["footnote"], pre, lang)}</p>
</div>
<section class="shell" style="margin-top:56px">
  <div class="band"><div><h2>{E(f["cta_h"])}</h2><p style="margin-top:12px">{E(f["cta_p"])}</p></div>
  <div class="row"><a class="btn btn-primary" href="{pre}{lang}/guide/">{E(c["c"]["nav_guide"])}{icon("arrow")}</a><a class="btn btn-ghost" href="{pre}{lang}/pricing/">{E(c["c"]["nav_pricing"])}</a></div></div>
</section>
</main>'''


def guide(c, lang, pre):
    g = c["guide"]
    toc = "".join(f'<li><a href="#{ch["id"]}">{E(ch["short"])}</a></li>' for ch in g["chapters"])
    chapters = []
    for i, ch in enumerate(g["chapters"], 1):
        body = fill(ch.get("body", ""), pre, lang)
        if ch.get("tabs"):
            tid = ch["id"]
            bar = "".join(
                f'<button type="button" role="tab" id="{tid}-t{j}" aria-controls="{tid}-p{j}" aria-selected="{"true" if j == 0 else "false"}">{E(lbl)}</button>'
                for j, (lbl, _) in enumerate(ch["tabs"]))
            panels = "".join(
                f'<div class="tab-panel" role="tabpanel" id="{tid}-p{j}" aria-labelledby="{tid}-t{j}"><h3 class="tab-title">{E(lbl)}</h3>{fill(htm, pre, lang)}</div>'
                for j, (lbl, htm) in enumerate(ch["tabs"]))
            body += f'<div class="tabs"><div class="tabs-bar" role="tablist">{bar}</div>{panels}</div>'
        body += fill(ch.get("after", ""), pre, lang)
        if ch.get("anno"):
            pins = "".join(f'<span class="pin" style="top:{y}%">{k}</span>' for k, (y, _, _) in enumerate(ch["anno"], 1))
            legend = "".join(f"<li><b>{E(t)}</b><span>{fill(d, pre, lang)}</span></li>" for _, t, d in ch["anno"])
            media = f'<div class="anno">{device(pre, lang, ch["shot"], ch["shot_alt"], "sm")}{pins}</div>'
            content = f'<div class="split wide" style="margin-top:20px">{media}<ol class="legend">{legend}</ol></div>{fill(ch.get("tail", ""), pre, lang)}'
        elif ch.get("shot"):
            if ch["shot"] == "08":
                media = f'<img class="report-shot" src="{pre}img/app/{lang}-08.webp?v={V}" width="1000" height="756" loading="lazy" decoding="async" alt="{E(ch["shot_alt"])}">'
                content = f'<div class="prose">{body}</div><div style="margin-top:24px">{media}</div>'
            else:
                content = f'<div class="split"><div class="prose">{body}</div>{device(pre, lang, ch["shot"], ch["shot_alt"], "sm")}</div>'
        else:
            content = f'<div class="prose">{body}</div>'
        chapters.append(f'''<section class="chapter" id="{ch["id"]}">
  <span class="chapter-no">{E(g["step"])} {i}</span>
  <h2>{E(ch["h"])}</h2>
  {f'<p>{fill(ch["intro"], pre, lang)}</p>' if ch.get("intro") else ""}
  {content}
</section>''')
    return f'''<main id="main">
<section class="page-hero"><div class="shell"><span class="kicker">{E(g["kicker"])}</span><h1>{E(g["h1"])}</h1><p>{E(g["lead"])}</p></div></section>
<div class="shell" style="margin-top:28px">
  <div class="guide">
    <aside><details class="gtoc" open><summary>{E(g["toc_label"])}</summary><ol>{toc}</ol></details></aside>
    <div>{"".join(chapters)}
      <div class="band"><div><h2>{E(g["cta_h"])}</h2><p style="margin-top:12px">{E(g["cta_p"])}</p></div>
      <div class="row"><a class="btn btn-primary" href="{pre}support/?l={lang}">{E(c["c"]["nav_support"])}{icon("arrow")}</a><a class="btn btn-ghost" href="{pre}{lang}/faq/">{E(c["c"]["nav_faq"])}</a></div></div>
    </div>
  </div>
</div>
</main>'''


def pricing(c, lang, pre):
    p = c["pricing"]
    plans = []
    for pl in p["plans"]:
        badge = f'<span class="badge">{E(pl["badge"])}</span>' if pl.get("badge") else ""
        plans.append(f'''<article class="plan{' best' if pl.get("badge") else ''}">{badge}
  <h3>{E(pl["name"])}</h3>
  <div class="price num">{E(pl["price"])} <small>{E(pl["per"])}</small></div>
  <p>{fill(pl["note"], pre, lang)}</p>
</article>''')
    rows = "".join(
        f'<tr><td>{fill(name, pre, lang)}</td><td class="c">{yes if free else no}</td><td class="c">{yes if pro else no}</td></tr>'
        for name, free, pro in p["rows"]
        for yes, no in [('<span class="yes" aria-label="' + E(c["c"]["yes"]) + '">✓</span>', '<span class="no" aria-label="' + E(c["c"]["no"]) + '">—</span>')])
    fine = "".join(f"<p>{fill(x, pre, lang)}</p>" for x in p["fine"])
    return f'''<main id="main">
<section class="page-hero"><div class="shell"><span class="kicker">{E(p["kicker"])}</span><h1>{E(p["h1"])}</h1><p>{E(p["lead"])}</p></div></section>
<section class="section-tight"><div class="shell">
  <div class="plans" style="margin-top:12px">{"".join(plans)}</div>
  <p class="note" style="margin-top:24px">{fill(p["trial"], pre, lang)}</p>
</div></section>
<section class="section-tight"><div class="shell">
  <div class="head"><h2>{E(p["compare_h"])}</h2><p>{E(p["compare_p"])}</p></div>
  <table class="compare"><thead><tr><th scope="col">{E(p["col_feature"])}</th><th scope="col" class="c">{E(c["c"]["free"])}</th><th scope="col" class="c">Pro</th></tr></thead><tbody>{rows}</tbody></table>
  <div class="fine">{fine}</div>
</div></section>
<section class="shell" style="margin-top:40px">
  <div class="band"><div><h2>{E(p["cta_h"])}</h2><p style="margin-top:12px">{E(p["cta_p"])}</p></div>
  <div class="row">{store_badges(c, pre)}</div></div>
</section>
</main>'''


def faq(c, lang, pre):
    f = c["faq"]
    groups = []
    for g in f["groups"]:
        qa = "".join(f'<details class="qa"><summary>{E(q)}</summary><div class="a">{fill(a, pre, lang)}</div></details>'
                     for q, a in g["items"])
        groups.append(f'<section class="faq-group"><h2>{E(g["h"])}</h2>{qa}</section>')
    return f'''<main id="main">
<section class="page-hero"><div class="shell"><span class="kicker">{E(f["kicker"])}</span><h1>{E(f["h1"])}</h1><p>{E(f["lead"])}</p></div></section>
<div class="shell doc" style="margin-top:32px;max-width:860px">{"".join(groups)}
  <div class="card"><h3 style="margin-top:0">{E(f["more_h"])}</h3><p>{E(f["more_p"])}</p>
  <a class="mail" href="mailto:tachox.app@gmail.com?subject=TachoX">{icon("mail")}tachox.app@gmail.com</a></div>
</div>
</main>'''


def lang_page(lang, page):
    c = C[lang]
    depth = 1 + (1 if page else 0)
    pre = rel(depth)
    meta = c["meta"][page or "home"]
    alternates = [(l, page_url(l, page)) for l in LANGS]
    lang_links = [(l, f"{pre}{page_url(l, page)}") for l in LANGS]
    body = {"": home, "features": features, "guide": guide, "pricing": pricing, "faq": faq}[page](c, lang, pre)
    out = head(lang, meta[0], meta[1], pre, page_url(lang, page), alternates)
    out += header(c, lang, pre, page or "home", lang_links) + "\n" + body + "\n" + footer(c, lang, pre) + "\n</body>\n</html>\n"
    write(os.path.join(page_url(lang, page), "index.html"), out)


def multi_page(key):
    """privacy/ and support/: one URL for all four languages (?l=xx), as the apps link them."""
    pre = "../"
    ru = C["ru"]
    if key == "privacy":
        raw = open(os.path.join(ROOT, "tools", "privacy-sections.html"), encoding="utf-8").read()
        for l in LANGS:
            raw = raw.replace(f'<section class="lang" data-l="{l}" lang="{l}">\n    <h2>',
                              f'<section class="lang" data-l="{l}" lang="{l}">\n    <h2 data-title="{E(C[l]["meta"]["privacy"][0])}">')
        sections = raw
    else:
        parts = []
        for l in LANGS:
            s = C[l]["support"]
            items = "".join(f'<details class="qa"><summary>{E(q)}</summary><div class="a">{fill(a, pre, l)}</div></details>' for q, a in s["items"])
            parts.append(f'''<section class="lang" data-l="{l}" lang="{l}">
    <span class="kicker">TachoX</span>
    <h2 data-title="{E(C[l]["meta"]["support"][0])}">{E(s["h"])}</h2>
    <div class="contact" style="margin-top:20px">
      <div class="card"><h3 style="margin-top:0">{E(s["write_h"])}</h3><p>{E(s["intro"])}</p>
        <a class="mail" href="mailto:tachox.app@gmail.com?subject=TachoX">{icon("mail")}tachox.app@gmail.com</a>
        <p style="margin-top:14px;font-size:15px">{E(s["tip"])}</p></div>
      <div class="card"><h3 style="margin-top:0">{E(s["self_h"])}</h3><p>{E(s["self_p"])}</p>
        <p style="margin-top:14px;display:flex;flex-wrap:wrap;gap:10px"><a class="btn btn-line" href="{pre}{l}/guide/">{E(C[l]["c"]["nav_guide"])}</a><a class="btn btn-line" href="{pre}{l}/faq/">{E(C[l]["c"]["nav_faq"])}</a></p></div>
    </div>
    <h2 style="font-size:24px;margin:40px 0 14px">{E(s["quick_h"])}</h2>
    {items}
    <p style="margin-top:20px"><a href="{pre}privacy/?l={l}">{E(C[l]["c"]["nav_privacy"])}</a></p>
  </section>''')
        sections = "\n".join(parts)
    meta = ru["meta"][key]
    out = head("ru", meta[0], meta[1], pre, f"{key}/", [])
    lang_links = [(l, f"?l={l}") for l in LANGS]
    out += header(ru, "ru", pre, key if key == "support" else "", lang_links, dyn=True)
    out += f'\n<main id="main"><div class="shell doc" style="padding-top:40px">\n{sections}\n</div></main>\n'
    out += footer(ru, "ru", pre, dyn=True) + "\n</body>\n</html>\n"
    write(os.path.join(key, "index.html"), out)


def root_page():
    links = "".join(f'<a href="{l}/" lang="{l}" hreflang="{l}" data-lang="{l}">{LANG_NAMES[l]}</a>' for l in LANGS)
    alternates = "".join(f'\n<link rel="alternate" hreflang="{l}" href="{SITE}/{l}/">' for l in LANGS)
    out = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>TachoX</title>
<meta name="description" content="{E(C["en"]["meta"]["home"][1])}">
<meta name="theme-color" content="#101a29">
<link rel="canonical" href="{SITE}/">{alternates}
<link rel="alternate" hreflang="x-default" href="{SITE}/">
<meta property="og:title" content="TachoX">
<meta property="og:description" content="{E(C["en"]["meta"]["home"][1])}">
<meta property="og:image" content="{SITE}/img/og.jpg">
<link rel="icon" type="image/png" href="img/favicon-64.png">
<link rel="apple-touch-icon" href="img/icon-192.png">
<script>
(function () {{
  var langs = ["ru", "uk", "pl", "en"], l = null;
  try {{ l = localStorage.getItem("tachox.lang"); }} catch (e) {{}}
  if (langs.indexOf(l) < 0) {{
    var list = navigator.languages || [navigator.language || "en"];
    for (var i = 0; i < list.length && langs.indexOf(l) < 0; i++) {{
      var c = String(list[i]).slice(0, 2).toLowerCase();
      if (c === "be") c = "ru";
      if (langs.indexOf(c) >= 0) l = c;
    }}
  }}
  location.replace((langs.indexOf(l) >= 0 ? l : "en") + "/" + location.hash);
}})();
</script>
<link rel="stylesheet" href="assets/site.css?v={V}">
<script src="assets/site.js?v={V}" defer></script>
</head>
<body>
<main class="chooser"><div class="chooser-box">
  <img src="img/icon-192.png" width="88" height="88" alt="">
  <h1>Tacho<span class="x">X</span></h1>
  <p>Выберите язык · Оберіть мову · Wybierz język · Choose your language</p>
  <nav aria-label="Language">{links}</nav>
</div></main>
</body>
</html>
'''
    write("index.html", out)


def not_found():
    links = "".join(f'<a href="/{l}/" lang="{l}">{E(C[l]["c"]["not_found"])}</a>' for l in LANGS)
    write("404.html", f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>TachoX — 404</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="#101a29">
<link rel="icon" type="image/png" href="/img/favicon-64.png">
<link rel="stylesheet" href="/assets/site.css?v={V}">
</head>
<body>
<main class="chooser"><div class="chooser-box">
  <img src="/img/icon-192.png" width="88" height="88" alt="">
  <h1>404</h1>
  <p>Tacho<span class="x">X</span></p>
  <nav>{links}</nav>
</div></main>
</body>
</html>
''')


def sitemap():
    urls = [""] + [page_url(l, p) for l in LANGS for p in PAGES] + ["support/", "privacy/"]
    body = "".join(f"<url><loc>{SITE}/{u}</loc></url>\n" for u in urls)
    write("sitemap.xml", f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n')
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n")


if __name__ == "__main__":
    for l in LANGS:
        for p in PAGES:
            lang_page(l, p)
    multi_page("privacy")
    multi_page("support")
    root_page()
    not_found()
    sitemap()
    print("built")
