"""base_game.py - a BaseGame ősosztály, amiből a két játék származik.

Ami mindkét játékban ugyanaz (fejléc, gombok, hang, időzítők, eredménypanel,
ranglista), az itt van, így csak egyszer kellett megírni.
"""
import io
import math
import struct
import threading
import tkinter as tk
import wave

import settings as cfg

try:
    import winsound      # ez csak Windowson van meg
except ImportError:
    winsound = None


# ------------------------------------------------------------ kis segédfüggvények
def format_time(seconds):
    """75 másodpercből "01:15" lesz."""
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


def mix_color(color_a, color_b, ratio):
    """Két színt kever (ratio=0: az első szín, ratio=1: a második)."""
    a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#{:02x}{:02x}{:02x}".format(*[round(x + (y - x) * ratio) for x, y in zip(a, b)])


def rounded_rect(canvas, x0, y0, x1, y1, radius, **options):
    """Lekerekített téglalapot rajzol."""
    radius = max(0, min(radius, (x1 - x0) / 2, (y1 - y0) / 2))
    points = [x0 + radius, y0, x1 - radius, y0, x1, y0, x1, y0 + radius,
              x1, y1 - radius, x1, y1, x1 - radius, y1, x0 + radius, y1,
              x0, y1, x0, y1 - radius, x0, y0 + radius, x0, y0]
    return canvas.create_polygon(points, smooth=True, **options)


def styled_button(parent, text, command, primary=False, font_size=11, padx=18, pady=8):
    """Szép gomb (egy Label, amire kattintva lefut a command)."""
    label = tk.Label(parent, text=text, fg=cfg.TEXT, cursor="hand2", padx=padx, pady=pady,
                     font=(cfg.FONT_BOLD, font_size))
    set_button_state(label, primary)
    label.bind("<Enter>", lambda event: label.config(bg=label.hover_color))
    label.bind("<Leave>", lambda event: label.config(bg=label.base_color))
    label.bind("<Button-1>", lambda event: command())
    return label


def set_button_state(label, active):
    """Kiemelt (active=True) vagy sima színű lesz a gomb."""
    label.base_color = cfg.ACCENT if active else cfg.PANEL_HI
    label.hover_color = cfg.ACCENT_HI if active else cfg.BUTTON_HOVER
    label.config(bg=label.base_color)


def get_rank(level):
    """A Simon szintjéhez tartozó címet adja vissza (pl. 9. szint -> "Haladó")."""
    title = cfg.RANKS[0][1]
    for needed_level, name in cfg.RANKS:
        if level >= needed_level:
            title = name
    return title


def make_wav(frequency, ms):
    """Egy hangot készít szinuszhullámból a memóriában (nincs szükség hangfájlra)."""
    rate = cfg.SAMPLE_RATE
    count = int(rate * ms / 1000)
    samples = []
    for i in range(count):
        fade_in = min(1.0, i / 100)                 # puha indulás
        fade_out = math.exp(-5 * i / count)         # lassú lecsengés
        value = (math.sin(2 * math.pi * frequency * i / rate)
                 + 0.3 * math.sin(4 * math.pi * frequency * i / rate))
        samples.append(int(value * fade_in * fade_out * 12000 * cfg.SOUND_VOLUME))

    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(struct.pack("<%dh" % count, *samples))
    return stream.getvalue()


# ------------------------------------------------------------ BaseGame
class BaseGame:
    """A két játék közös őse."""

    sound_enabled = cfg.SOUND_ENABLED     # a hang ki-be kapcsolása mindkét játékra érvényes

    def __init__(self, root, score_manager, on_exit):
        self.root = root                          # a főablak
        self.score_manager = score_manager        # a ranglistát kezelő objektum
        self.on_exit = on_exit                    # ezt hívjuk, ha vissza kell lépni a menübe
        self.frame = tk.Frame(root, bg=cfg.BG)    # a játék saját kerete
        self.timers = []                          # a várakozó időzítők listája
        self.overlay = None                       # az eredménypanel (ha éppen látszik)
        self.sound_button = None                  # a hang gomb
        self.side = None                          # a bal oldali sáv
        self.area = None                          # a játéktér (jobb oldal)
        self.bottom = None                        # az oldalsáv alsó része (gombok)

    def start(self):
        """A játékok felülírják: felépítik a felületet és elindítják a játékot."""
        raise NotImplementedError

    def new_game(self):
        """A játékok felülírják: új játékot indítanak."""
        raise NotImplementedError

    def category(self):
        """A játékok felülírják: a ranglista kategóriáját adják vissza."""
        raise NotImplementedError

    def stop(self):
        """Leállítja az időzítőket, és leveszi a billentyűparancsokat."""
        self.cancel_all()
        for key in ("<Escape>", "<space>", "<Key-m>", "<Key-h>", "<Key-1>", "<Key-2>", "<Key-3>", "<Key-4>"):
            self.root.unbind(key)

    # ------------------------------------------------------------ időzítők
    def later(self, ms, function, *arguments):
        """Ennyi ezredmásodperc múlva meghívja a függvényt."""
        timer = self.root.after(ms, function, *arguments)
        self.timers.append(timer)
        return timer

    def cancel_all(self):
        """Az összes várakozó időzítőt megszakítja."""
        for timer in self.timers:
            self.root.after_cancel(timer)
        self.timers = []

    # ------------------------------------------------------------ hang
    def play_melody(self, notes):
        """Hangokat játszik egymás után. notes: (frekvencia, hossz ms) párok listája.

        Külön szálon fut, hogy a játék ne akadjon meg. Csak Windowson szól.
        """
        if not BaseGame.sound_enabled or winsound is None:
            return

        def play():
            try:
                for frequency, ms in notes:
                    winsound.PlaySound(make_wav(frequency, ms), winsound.SND_MEMORY)
            except Exception:
                pass    # ha a hang nem megy, a játék csendben fut tovább

        threading.Thread(target=play, daemon=True).start()

    def play_tone(self, frequency, ms):
        """Egyetlen hangot játszik le."""
        self.play_melody([(frequency, ms)])

    def sound_text(self):
        """A hang gomb felirata."""
        return "Hang: be" if BaseGame.sound_enabled else "Hang: ki"

    def change_sound(self):
        """Hang ki-be."""
        BaseGame.sound_enabled = not BaseGame.sound_enabled
        if self.sound_button is not None:
            self.sound_button.config(text=self.sound_text())

    # ------------------------------------------------------------ közös felület
    def make_layout(self, title):
        """Bal oldalon oldalsáv (cím, számlálók, gombok), jobb oldalon a játéktér.

        A játéktér kitölti az ablak maradék részét, így teljes képernyőn is jól néz ki.
        A rekord feliratát adja vissza.
        """
        self.side = tk.Frame(self.frame, bg=cfg.PANEL, width=cfg.SIDEBAR_WIDTH)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)                      # az oldalsáv szélessége fix
        tk.Frame(self.frame, bg=cfg.BORDER, width=1).pack(side="left", fill="y")
        self.area = tk.Frame(self.frame, bg=cfg.BG)
        self.area.pack(side="left", fill="both", expand=True)

        # az alsó gombok helyét előre lefoglaljuk, hogy kis ablaknál se csússzanak ki
        self.bottom = tk.Frame(self.side, bg=cfg.PANEL)
        self.bottom.pack(side="bottom", fill="x", padx=20, pady=(0, 16))

        tk.Label(self.side, text=cfg.APP_NAME.upper(), bg=cfg.PANEL, fg=cfg.ACCENT_HI,
                 font=(cfg.FONT_BOLD, 10), anchor="w").pack(fill="x", padx=22, pady=(20, 0))
        tk.Label(self.side, text=title, bg=cfg.PANEL, fg=cfg.TEXT,
                 font=(cfg.FONT_BOLD, 20), anchor="w").pack(fill="x", padx=22)
        best_label = tk.Label(self.side, bg=cfg.PANEL, fg=cfg.GOLD,
                              font=(cfg.FONT_FAMILY, 11), anchor="w")
        best_label.pack(fill="x", padx=22, pady=(2, 14))
        return best_label

    def make_chip(self, parent):
        """Számláló-felirat (sötét doboz)."""
        return tk.Label(parent, bg=cfg.PANEL_HI, fg=cfg.TEXT, font=(cfg.FONT_BOLD, 12),
                        padx=14, pady=10, anchor="w")

    def make_choice(self, parent, text, names, command):
        """Választógombok sora (pl. nehézségek). Egy {név: gomb} szótárat ad vissza."""
        tk.Label(parent, text=text, bg=cfg.PANEL, fg=cfg.MUTED,
                 font=(cfg.FONT_FAMILY, 10), anchor="w").pack(fill="x", pady=(12, 4))
        group = tk.Frame(parent, bg=cfg.PANEL_HI, padx=3, pady=3)
        group.pack(fill="x")
        buttons = {}
        for name in names:
            button = styled_button(group, name, lambda n=name: command(n),
                                   font_size=10, padx=6, pady=6)
            button.pack(side="left", expand=True, fill="x")
            buttons[name] = button
        return buttons

    def make_tile(self, parent, size, command, row, column):
        """Egy négyzet alakú gombot (tk.Button) tesz a rácsba. A gombot adja vissza.

        A gomb egy négyzet alakú keretben (cell) van, így a mérete és a szélessége
        is állítható (átméretezés, kártyafordítás).
        """
        cell = tk.Frame(parent, width=size, height=size, bg=cfg.BG)
        cell.grid(row=row, column=column, padx=5, pady=5)
        button = tk.Button(cell, bd=0, relief="flat", cursor="hand2", takefocus=0,
                           highlightthickness=2, command=command)
        button.place(relx=0.5, rely=0.5, anchor="center", relwidth=1.0, relheight=1.0)
        button.cell = cell
        return button

    def fit_tiles(self, buttons, rows, cols, font_family, font_ratio):
        """A gombokat a játéktér méretéhez igazítja (négyzetek maradnak)."""
        width = max(self.area.winfo_width(), 300)
        height = max(self.area.winfo_height(), 300)
        size = min((width - 60) // cols, (height - 60) // rows) - 12
        size = max(50, min(size, cfg.MAX_TILE))
        for button in buttons:
            button.cell.config(width=size, height=size)
            button.config(font=(font_family, int(size * font_ratio), "bold"))

    def make_buttons(self, hint):
        """Az oldalsáv alján: Új játék, Ranglista, Hang, Vissza a menübe + billentyűtippek."""
        grid = tk.Frame(self.bottom, bg=cfg.PANEL)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="gomb")
        grid.columnconfigure(1, weight=1, uniform="gomb")
        styled_button(grid, "Új játék", self.new_game, primary=True, pady=9).grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=3)
        styled_button(grid, "Ranglista", lambda: self.show_scores(self.category()),
                      pady=9).grid(row=1, column=0, sticky="ew", padx=(0, 3), pady=3)
        self.sound_button = styled_button(grid, self.sound_text(), self.change_sound, pady=9)
        self.sound_button.grid(row=1, column=1, sticky="ew", padx=(3, 0), pady=3)
        styled_button(grid, "Vissza a menübe", self.back_to_menu, pady=9).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=3)
        tk.Label(self.bottom, text=hint, bg=cfg.PANEL, fg=cfg.MUTED, justify="left",
                 wraplength=270, font=(cfg.FONT_FAMILY, 9)).pack(anchor="w", pady=(8, 0))

    def set_keys(self):
        """Billentyűk: Esc = menü, szóköz = új játék, M = hang."""
        self.root.bind("<Escape>", lambda event: self.back_to_menu())
        self.root.bind("<space>", lambda event: self.new_game())
        self.root.bind("<Key-m>", lambda event: self.change_sound())

    # ------------------------------------------------------------ eredménypanel
    def show_overlay(self, title, lines, highlight="", stars=""):
        """A játéktér közepére eredménypanelt tesz Új játék és Főmenü gombbal."""
        self.hide_overlay()
        box = tk.Frame(self.area, bg=cfg.PANEL, padx=48, pady=30,
                       highlightbackground=cfg.BORDER, highlightthickness=1)
        tk.Label(box, text=title, bg=cfg.PANEL, fg=cfg.TEXT,
                 font=(cfg.FONT_BOLD, 26)).pack()
        if stars:
            tk.Label(box, text=stars, bg=cfg.PANEL, fg=cfg.GOLD,
                     font=(cfg.SYMBOL_FONT, 30)).pack(pady=(4, 0))
        if highlight:
            tk.Label(box, text=f"  {highlight}  ", bg=cfg.SUCCESS, fg=cfg.BG, pady=3,
                     font=(cfg.FONT_BOLD, 12)).pack(pady=(8, 0))
        for line in lines:
            tk.Label(box, text=line, bg=cfg.PANEL, fg=cfg.MUTED,
                     font=(cfg.FONT_FAMILY, 13)).pack(pady=(6, 0))
        buttons = tk.Frame(box, bg=cfg.PANEL)
        buttons.pack(pady=(24, 0))
        styled_button(buttons, "Új játék", self.new_game, primary=True).pack(side="left", padx=6)
        styled_button(buttons, "Főmenü", self.back_to_menu).pack(side="left", padx=6)
        box.place(relx=0.5, rely=0.5, anchor="center")
        box.lift()
        self.overlay = box

    def hide_overlay(self):
        """Eltünteti az eredménypanelt."""
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None

    # ------------------------------------------------------------ ranglista
    def show_scores(self, category):
        """Felugró ablakban megmutatja az adott kategória top 5 eredményét."""
        window = tk.Toplevel(self.root)
        window.title("Ranglista")
        window.configure(bg=cfg.BG, padx=40, pady=26)
        window.resizable(False, False)

        mode, _, level = category.partition("_")
        mode_name = "Kártyapár-kereső" if mode == "memory" else "Színsorozat"
        tk.Label(window, text="Ranglista", bg=cfg.BG, fg=cfg.TEXT,
                 font=(cfg.FONT_BOLD, 22)).pack()
        tk.Label(window, text=f"{mode_name} – {level}", bg=cfg.BG, fg=cfg.ACCENT_HI,
                 font=(cfg.FONT_FAMILY, 12)).pack(pady=(0, 14))

        top = self.score_manager.get_top(category)
        if not top:
            tk.Label(window, text="Még nincs eredmény ezen a szinten.", bg=cfg.BG,
                     fg=cfg.MUTED, font=(cfg.FONT_FAMILY, 12)).pack(pady=10)
        medals = [cfg.GOLD, "#c9d1e3", "#d08c5b"]       # arany, ezüst, bronz
        for rank, entry in enumerate(top, start=1):
            if "level" in entry:
                text = f"{entry['level']}. szint  ·  {get_rank(entry['level'])}"
            else:
                text = f"{entry.get('moves', '?')} lépés · {format_time(entry.get('seconds', 0))}"
            color = medals[rank - 1] if rank <= 3 else cfg.TEXT
            tk.Label(window, text=f"{rank}.   {text}", bg=cfg.PANEL, fg=color, anchor="w",
                     width=28, padx=16, pady=9, font=(cfg.FONT_BOLD, 13)).pack(pady=2)

        styled_button(window, "Bezárás", window.destroy).pack(pady=(18, 0))
        window.bind("<Escape>", lambda event: window.destroy())

    # ------------------------------------------------------------ visszalépés
    def back_to_menu(self):
        """Leállítja a játékot, bezárja a keretét, és visszalép a főmenübe."""
        self.stop()
        self.frame.destroy()
        self.on_exit()
