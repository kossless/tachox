#!/usr/bin/env python3
"""Draws img/og-<lang>.jpg, the picture shown when a link to the site is shared (needs ImageMagick).

Run `python3 tools/share_images.py` from the repo root after changing a title or an app picture.
"""
import shutil, subprocess

FONT = "../kabina-android/app/src/main/res/font/"
BOLD, SEMI = FONT + "nunito_900.ttf", FONT + "nunito_600.ttf"
TEXT = {
    "ru": ("Тахограф\nпо Bluetooth", "Вождение и отдых по 561/2006,\nавтоматически, без лишних устройств"),
    "uk": ("Тахограф\nпо Bluetooth", "Водіння і відпочинок за 561/2006,\nавтоматично, без зайвих пристроїв"),
    "pl": ("Tachograf\nprzez Bluetooth", "Jazda i odpoczynek wg 561/2006,\nautomatycznie, bez dodatkowych urządzeń"),
    "en": ("Tachograph\nover Bluetooth", "Driving and rest under 561/2006,\nautomatic, no extra device"),
    "de": ("Fahrtenschreiber\nper Bluetooth", "Lenk- und Ruhezeiten nach 561/2006,\nautomatisch, ohne Zusatzgerät"),
    "fr": ("Tachygraphe\npar Bluetooth", "Conduite et repos selon 561/2006,\nautomatiques, sans boîtier"),
    "es": ("Tacógrafo\npor Bluetooth", "Conducción y descanso según 561/2006,\nautomáticos, sin aparatos"),
    "it": ("Tachigrafo\nvia Bluetooth", "Guida e riposo secondo 561/2006,\nin automatico, senza dispositivi"),
}

for lang, (title, line) in TEXT.items():
    subprocess.run([
        "magick", "img/tachox-road.webp", "-resize", "1200x630^", "-gravity", "center", "-extent", "1200x630",
        "(", "-size", "630x1200", "gradient:#0B1422F2-#0B142240", "-rotate", "-90", ")", "-composite",
        "-gravity", "northwest", "-font", BOLD, "-pointsize", "58", "-fill", "white", "-annotate", "+70+66", "Tacho",
        "-fill", "#FF9500", "-annotate", "+232+66", "X",
        "-pointsize", "74", "-interline-spacing", "-14", "-fill", "white", "-annotate", "+70+196", title,
        "-font", SEMI, "-pointsize", "33", "-interline-spacing", "0", "-fill", "#F3C98B", "-annotate", "+70+420", line,
        "(", f"img/app/{lang}-01.webp", "-alpha", "set", "-resize", "380x", "(", "-size", "380x826", "xc:none", "-fill", "white",
        "-draw", "roundrectangle 0,0,379,825,46,46", ")", "-compose", "DstIn", "-composite", ")",
        "-compose", "over", "-geometry", "+760+62", "-composite",
        "-quality", "88", f"img/og-{lang}.jpg",
    ], check=True)
shutil.copy("img/og-en.jpg", "img/og.jpg")
