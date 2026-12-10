"""settings.py - a program beállításai (színek, méretek, számok egy helyen)."""

# Ablak és fájl
APP_NAME = "Mnemo"
WINDOW_SIZE = "800x700"
SCORE_FILE = "scores.json"     # ide mentjük a ranglistát
MAX_SCORES = 5                 # ennyi legjobb eredményt tartunk meg

# Színek és betűk
BG = "#11131a"                 # háttér
TEXT = "#eef0f6"               # szöveg
MUTED = "#8b93a7"              # halvány szöveg
BUTTON = "#232838"             # gomb
ACCENT = "#6366f1"             # kiemelés
GREEN = "#34d399"              # megtalált pár
CARD_BACK = "#2a3045"          # lefordított kártya
CARD_FACE = "#f3f4f9"          # felfordított kártya
CARD_TEXT = "#1f2937"          # a kártyán lévő jel színe
FONT = "Segoe UI"
SYMBOL_FONT = "Segoe UI Symbol"

# Kártyapár-kereső: nehézségi szint -> (sorok, oszlopok)
DIFFICULTIES = {"Könnyű": (3, 4), "Közepes": (4, 4), "Nehéz": (4, 6)}
SYMBOLS = ["★", "♥", "♦", "♣", "♠", "♪", "☀", "☾", "☂", "✿", "☺", "⚑"]
MISMATCH_DELAY = 1000          # ennyi ideig látszik a rossz páros (ms)

# Simon: a négy szín (alapszín, világos szín)
SIMON_COLORS = [("#166534", "#4ade80"),   # zöld
                ("#991b1b", "#f87171"),   # piros
                ("#a16207", "#facc15"),   # sárga
                ("#1e40af", "#60a5fa")]   # kék
# sebesség -> ennyi ideig világít egy szín (ms)
SIMON_SPEEDS = {"Lassú": 800, "Normál": 500, "Gyors": 300}
SIMON_GAP = 250                # szünet két villanás között (ms)
