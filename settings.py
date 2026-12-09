"""settings.py - a program közös beállításai.

Minden szín, méret és szám itt van egy helyen, a többi fájl innen olvassa ki.
Ha valamit át akarunk állítani (pl. a színeket), elég itt módosítani.
"""

# ------------------------------------------------------------ Általános
APP_NAME = "Mnemo"
WINDOW_WIDTH = 1000           # az ablak kezdeti mérete
WINDOW_HEIGHT = 700
SIDEBAR_WIDTH = 320           # a játékok bal oldali sávjának szélessége
MAX_TILE = 260                # egy kártya / színes gomb legnagyobb mérete (teljes képernyőn)
SCORE_FILE = "scores.json"    # ide mentjük a ranglistát (futás közben jön létre)
MAX_SCORES = 5                # ennyi eredményt őrzünk kategóriánként

SOUND_ENABLED = True          # induláskor szóljon-e a hang
SOUND_VOLUME = 0.6            # hangerő (0 és 1 között)
SAMPLE_RATE = 22050           # a hangok minősége

# ------------------------------------------------------------ Színek és betűk
BG = "#0d0f14"                # a program háttere
PANEL = "#151821"             # oldalsáv, kártyák háttere
PANEL_HI = "#1f2431"          # gombok, számlálók háttere
BUTTON_HOVER = "#2b3244"      # gomb, ha fölötte az egér
BORDER = "#262c3b"            # vékony keretek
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

CARD_BACK = "#1a1f2e"         # lefordított kártya
CARD_BACK_HI = "#252c42"      # lefordított kártya, ha fölötte az egér
CARD_BORDER = "#2c3450"
CARD_PATTERN = "#3a4368"      # a kártyahát mintája
CARD_FACE = "#f3f4f9"         # felfordított kártya
CARD_MATCHED = "#d3f5e3"      # megtalált pár

HINTS_PER_GAME = 2            # ennyi segítség jár egy játékra (mindegyik 2 lépésbe kerül)
MISMATCH_DELAY = 900          # ennyi ideig látszik a rossz páros (ms)
# Játék elején ennyi ideig látszanak a kártyák, hogy meg lehessen jegyezni őket (ms)
PREVIEW_MS = {"Könnyű": 2200, "Közepes": 2000, "Nehéz": 2600}
# Csillagok -> cím a játék végén
MEMORY_RANKS = {3: "Memóriamester", 2: "Ügyes játékos", 1: "Gyakorolj még!"}

# ------------------------------------------------------------ Színsorozat (Simon)
# (alapszín, felvillanó szín) - sorrend: zöld, piros, sárga, kék
SIMON_COLORS = [("#166534", "#4ade80"), ("#991b1b", "#f87171"),
                ("#a16207", "#facc15"), ("#1e40af", "#60a5fa")]
SIMON_TONES = [392, 330, 262, 494]    # a gombok hangjai (Hz)

# sebesség -> (felvillanás ideje ms, szünet két felvillanás között ms)
SIMON_SPEEDS = {"Lassú": (650, 280), "Normál": (480, 200), "Gyors": (320, 140)}
SIMON_SPEEDUP = 8             # minden körben ennyi ms-mal gyorsabb a lejátszás
SIMON_MIN_FLASH = 120         # ennél gyorsabb nem lesz
# Simon rangok: (ennyi szinttől, cím)
RANKS = [(0, "Újonc"), (4, "Tanuló"), (8, "Haladó"), (12, "Profi"), (16, "Mester"), (20, "Legenda")]

# Tippek a főmenüben (véletlenszerűen jelenik meg egy)
TIPS = ["Tipp: a kártyák helyét a játék elején jegyezd meg!",
        "Tipp: a Simonban segít, ha ritmusban mondod magadban a sorozatot.",
        "Tipp: a kombó (több találat egymás után) egyre magasabb hangot ad.",
        "Tipp: az 1-4 billentyűkkel is játszhatsz a Simonban.",
        "Tipp: az F11 billentyűvel teljes képernyőre válthatsz."]
