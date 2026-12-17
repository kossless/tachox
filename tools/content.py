"""Site texts. One module per language; build.py reads C and STORES."""
from content_ru import RU

try:
    from content_uk import UK
except ImportError:
    UK = RU
try:
    from content_pl import PL
except ImportError:
    PL = RU
try:
    from content_en import EN
except ImportError:
    EN = RU

C = {"ru": RU, "uk": UK, "pl": PL, "en": EN}

# Store links: fill in when the app is published; empty shows "coming soon".
STORES = {"apple": "", "google": ""}
