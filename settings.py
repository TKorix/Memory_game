"""settings.py - a program közös beállításai.

Minden szín, méret, szám és szöveg egy helyen van, a többi fájl innen olvassa ki.
Ha valamit át akarunk állítani (pl. a nehézséget vagy a színeket), elég itt módosítani.
"""

# ------------------------------------------------------------ Általános
APP_NAME = "Mnemo"
WINDOW_WIDTH = 1000           # az ablak kezdeti mérete
WINDOW_HEIGHT = 720
SIDEBAR_WIDTH = 330           # a játékok bal oldali sávjának szélessége
MAX_TILE = 250                # egy kártya / színes gomb legnagyobb mérete (teljes képernyőn)
SCORE_FILE = "scores.json"    # ide mentjük a ranglistát és a profilt
MAX_SCORES = 5                # ennyi legjobb eredményt őrzünk kategóriánként

SOUND_ENABLED = True          # induláskor szóljon-e a hang
SOUND_VOLUME = 0.6            # hangerő (0 és 1 között)
SAMPLE_RATE = 22050           # a hangok minősége

# ------------------------------------------------------------ Színek és betűk
BG = "#0b0d13"                # a program háttere
PANEL = "#141824"             # oldalsáv, kártyák háttere
PANEL_HI = "#1e2434"          # gombok, számlálók háttere
BUTTON_HOVER = "#2a3248"      # gomb, ha fölötte az egér
BORDER = "#252c3e"            # vékony keretek
ACCENT = "#6366f1"            # fő kiemelő szín
ACCENT_HI = "#818cf8"         # világosabb kiemelő szín
TEXT = "#f1f3f9"              # szövegszín
MUTED = "#8b93a7"             # halványabb szöveg
SUCCESS = "#34d399"           # zöld (siker)
DANGER = "#f87171"            # piros (hiba)
GOLD = "#fbbf24"              # arany (csillagok, rekord)

FONT_FAMILY = "Segoe UI"
FONT_BOLD = "Segoe UI Semibold"
FONT_LIGHT = "Segoe UI Light"
SYMBOL_FONT = "Segoe UI Symbol"

# ------------------------------------------------------------ Kártyapár-kereső
# nehézségi szint -> (sorok száma, oszlopok száma)
DIFFICULTIES = {
    "Könnyű": (3, 4),     # 12 kártya = 6 pár
    "Közepes": (4, 4),    # 16 kártya = 8 pár
    "Nehéz": (4, 6),      # 24 kártya = 12 pár
}
# A nehézségek részletei: ezek határozzák meg, mennyire nehéz a játék
#   label   - a szint beceneve
#   preview - ennyi ideig látszanak a kártyák a játék elején (ms)
#   hints   - hány segítség jár a játékra
#   xp      - a szerzett tapasztalati pontok szorzója
DIFFICULTY_INFO = {
    "Könnyű": {"label": "Bemelegítés", "preview": 3000, "hints": 3, "xp": 1.0},
    "Közepes": {"label": "Kihívás", "preview": 3200, "hints": 2, "xp": 1.4},
    "Nehéz": {"label": "Mesterfokozat", "preview": 3600, "hints": 1, "xp": 2.0},
}

# A kártyákon lévő szimbólumok (12 darab)
SYMBOLS = ["★", "♥", "♦", "♣", "♠", "♪", "☀", "☾", "☂", "✿", "☺", "⚑"]
# Témák: mi legyen a kártyákon (mindegyikből 12 darab kell)
THEMES = {
    "Jelek": SYMBOLS,
    "Betűk": list("ABCDEFGHIJKL"),
    "Számok": [str(n) for n in range(1, 13)],
}
# A szimbólumok színei (a téma elemeinek sorrendjében)
SYMBOL_COLORS = ["#f59e0b", "#ef4444", "#dc2626", "#059669", "#7c3aed", "#2563eb",
                 "#d97706", "#0ea5e9", "#0891b2", "#db2777", "#10b981", "#9333ea"]

CARD_BACK = "#1a2030"         # lefordított kártya
CARD_BACK_HI = "#262d45"      # lefordított kártya, ha fölötte az egér
CARD_BORDER = "#2c3550"
CARD_PATTERN = "#3b4570"      # a kártyahát mintája
CARD_FACE = "#f3f4f9"         # felfordított kártya
CARD_MATCHED = "#d3f5e3"      # megtalált pár

MISMATCH_DELAY = 900          # ennyi ideig látszik a rossz páros (ms)
DEAL_STAGGER = 22             # a kártyák "kiosztása" közti késleltetés (ms)

# Pontozás a kártyapár-keresőben
MATCH_POINTS = 100            # egy találat alappontja (a kombó szorozza)
MAX_COMBO = 5                 # a kombó legfeljebb ennyiszeres lehet
MISMATCH_PENALTY = 15         # rossz páros levonása
HINT_PENALTY = 150            # a segítség levonása
PERFECT_BONUS = 500           # hiba nélküli játék bónusza
NO_HINT_BONUS = 100           # segítség nélküli játék bónusza
TIME_BONUS_PER_SEC = 4        # a "par idő" alatti másodpercenként ennyi pont jár
PAR_SECONDS_PER_PAIR = 6      # a par idő: páronként ennyi másodperc

# ------------------------------------------------------------ Színsorozat (Simon)
# (alapszín, felvillanó szín) - sorrend: zöld, piros, sárga, kék
SIMON_COLORS = [("#166534", "#4ade80"), ("#991b1b", "#f87171"),
                ("#a16207", "#facc15"), ("#1e40af", "#60a5fa")]
SIMON_TONES = [392, 330, 262, 494]    # a gombok hangjai (Hz)

# sebesség -> (felvillanás ideje ms, szünet két felvillanás között ms)
SIMON_SPEEDS = {"Lassú": (680, 300), "Normál": (480, 200), "Gyors": (330, 140)}
# a sebességek részletei: label = becenév, xp = a pontok és a tapasztalat szorzója
SIMON_INFO = {
    "Lassú": {"label": "Nyugodt tempó", "xp": 1.0},
    "Normál": {"label": "Élénk tempó", "xp": 1.3},
    "Gyors": {"label": "Őrült tempó", "xp": 1.7},
}
SIMON_SPEEDUP = 8             # minden körben ennyi ms-mal gyorsabb a lejátszás
SIMON_MIN_FLASH = 120         # ennél gyorsabb nem lesz
SIMON_ROUND_POINTS = 10       # egy kör pontja = szint × ez × a sebesség szorzója

# ------------------------------------------------------------ Szintek és rangok
XP_BASE = 60                  # a játékos szintje: int((xp / XP_BASE) ** 0.5) + 1
XP_RECORD_BONUS = 25          # új rekordért ennyi tapasztalati pont jár
ACHIEVEMENT_XP = 40           # minden új eredményért ennyi tapasztalati pont jár
DAILY_XP_MULT = 2             # a napi kihívás tapasztalati pontjainak szorzója
# játékos rangok: (ennyi szinttől, cím)
RANKS = [(1, "Újonc"), (3, "Tanuló"), (5, "Haladó"), (8, "Profi"), (12, "Mester"), (16, "Legenda")]
# Simon rangok: (ennyi szinttől, cím)
SIMON_RANKS = [(0, "Újonc"), (4, "Tanuló"), (8, "Haladó"), (12, "Profi"), (16, "Mester"),
               (20, "Legenda")]
# Csillagok -> cím a játék végén
MEMORY_RANKS = {3: "Memóriamester", 2: "Ügyes játékos", 1: "Gyakorolj még!"}

# Eredmények (achievementek): (azonosító, név, leírás)
ACHIEVEMENTS = [
    ("first_win", "Első győzelem", "Teljesíts egy kártyapár-keresőt."),
    ("perfect", "Tökéletes memória", "Találd meg az összes párt egyetlen hiba nélkül."),
    ("combo5", "Kombókirály", "Érj el ×5 kombót."),
    ("lightning", "Villámkéz", "Fejezz be egy Könnyű játékot 30 másodperc alatt."),
    ("hard_clear", "Mesterfokozat", "Teljesíts egy Nehéz játékot."),
    ("no_hint_hard", "Segítség nélkül", "Teljesíts egy Nehéz játékot segítség nélkül."),
    ("three_stars", "Három csillag", "Szerezz 3 csillagot egy játékban."),
    ("daily_first", "Napi bajnok", "Teljesítsd a napi kihívást."),
    ("streak3", "Három nap egymás után", "Teljesítsd a napi kihívást 3 egymást követő napon."),
    ("simon5", "Jó emlékezet", "Érd el az 5. szintet a Simonban."),
    ("simon10", "Szuper emlékezet", "Érd el a 10. szintet a Simonban."),
    ("simon15", "Elmegép", "Érd el a 15. szintet a Simonban."),
    ("simon_fast", "Gyorsujjú", "Érd el a 8. szintet Gyors sebességen."),
    ("marathon", "Maraton", "Játssz 25 játékot."),
    ("collector", "Párgyűjtő", "Találj meg összesen 200 párt."),
    ("level5", "Rutinos", "Érd el az 5. játékos-szintet."),
]
ACHIEVEMENT_NAMES = {key: name for key, name, _text in ACHIEVEMENTS}

# Tippek a főmenüben (véletlenszerűen jelenik meg egy)
TIPS = ["Tipp: a kártyák helyét a játék elején jegyezd meg!",
        "Tipp: a Simonban segít, ha ritmusban mondod magadban a sorozatot.",
        "Tipp: a kombó (több találat egymás után) sokkal több pontot ad.",
        "Tipp: az 1-4 billentyűkkel is játszhatsz a Simonban.",
        "Tipp: a napi kihívás mindenkinek ugyanaz a pálya – nap mint nap új esély.",
        "Tipp: hiba nélküli játékért 500 bónuszpont jár.",
        "Tipp: az F11 billentyűvel teljes képernyőre válthatsz."]
