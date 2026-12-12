"""base_game.py - a BaseGame ősosztály, amiből a két játék származik.

Ami mindkét játékban ugyanaz (oldalsáv, időzítők, hang, effektek, eredménypanel,
ranglista, tapasztalat és eredmények), az itt van, így csak egyszer kellett megírni.
A hangokat a program maga állítja elő (szintetizálja) a memóriában, hangfájl nélkül.
"""
import io
import math
import random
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


def ease_out(t):
    """Lassuló mozgás: t=0..1 között 0-tól 1-ig megy, az elején gyors, a végén lassú."""
    return 1 - (1 - t) ** 3


def pick_title(ranks, level):
    """A rangok listájából kiválasztja a szinthez tartozó címet."""
    title = ranks[0][1]
    for needed_level, name in ranks:
        if level >= needed_level:
            title = name
    return title


def player_title(level):
    """A játékos-szinthez tartozó cím (pl. 5. szint -> "Haladó")."""
    return pick_title(cfg.RANKS, level)


def get_rank(level):
    """A Simon szintjéhez tartozó cím (pl. 9. szint -> "Haladó")."""
    return pick_title(cfg.SIMON_RANKS, level)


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


# ---------------------------------------------------------- hangszintézis
# stílus -> (lecsengés másodpercben a hang után, hangerő-szorzó)
_SOUND_STYLES = {
    "bell": (0.40, 1.0),     # csengő: puha, lecsengő hang (találat, siker)
    "organ": (0.06, 0.85),   # orgona: kitartott hang (Simon színek)
    "thud": (0.05, 1.0),     # puffanás: lefelé csúszó mély hang (rossz páros)
    "click": (0.01, 0.55),   # kattanás: nagyon rövid (kártyafordítás)
    "buzz": (0.05, 0.75),    # búgás: lefelé csúszó, érdes hang (hiba)
}
_BELL_PARTIALS = [(1.0, 1.00, 1.0), (2.0, 0.42, 1.7), (3.0, 0.20, 2.4), (4.07, 0.09, 3.2)]
_ORGAN_PARTIALS = [(1.0, 1.00), (2.0, 0.34), (3.0, 0.17), (4.0, 0.07)]
_sound_cache = {}


def _sample(style, frequency, t, length, phases):
    """Egy hangminta értéke a t időpontban (másodperc) az adott stílusban."""
    tau = 2 * math.pi
    if style == "bell":
        attack = min(1.0, t / 0.004)
        decay = 6.5 / length
        return attack * sum(amp * math.sin(tau * frequency * ratio * t) * math.exp(-t * decay * dm)
                            for ratio, amp, dm in _BELL_PARTIALS)
    if style == "organ":
        attack = min(1.0, t / 0.015)
        release = min(1.0, max(0.0, (length - t) / 0.06))
        return attack * release * sum(amp * math.sin(tau * frequency * ratio * t)
                                      for ratio, amp in _ORGAN_PARTIALS)
    if style == "thud":
        current = frequency * (0.5 + 0.5 * math.exp(-t * 18))
        phases[0] += tau * current / cfg.SAMPLE_RATE
        envelope = min(1.0, t / 0.003) * math.exp(-t * 15)
        return envelope * (math.sin(phases[0]) + 0.3 * math.sin(2 * phases[0]))
    if style == "click":
        current = 900 + 900 * math.exp(-t * 120)
        phases[0] += tau * current / cfg.SAMPLE_RATE
        return math.exp(-t * 130) * math.sin(phases[0])
    # buzz: két kissé elhangolt fűrészfog-szerű hang, lefelé csúszva
    current = frequency * (1 - 0.35 * t / length)
    phases[0] += tau * current / cfg.SAMPLE_RATE
    phases[1] += tau * current * 1.012 / cfg.SAMPLE_RATE
    envelope = min(1.0, t / 0.008) * max(0.0, 1 - t / length)
    return envelope * sum((math.sin(k * phases[0]) + math.sin(k * phases[1])) / k for k in range(1, 6))


def synthesize(notes, style="bell"):
    """Hangokból (frekvencia Hz, hossz ms) WAV adatot készít a memóriában."""
    key = (tuple(notes), style)
    if key in _sound_cache:
        return _sound_cache[key]

    tail, style_gain = _SOUND_STYLES[style]
    rate = cfg.SAMPLE_RATE
    total_ms = sum(duration for _frequency, duration in notes)
    buffer = [0.0] * (int(rate * (total_ms / 1000 + tail)) + 1)

    offset_ms = 0
    for frequency, duration in notes:
        start = int(rate * offset_ms / 1000)
        length = duration / 1000 + tail
        phases = [0.0, 0.0]
        for n in range(int(rate * length)):
            if start + n >= len(buffer):
                break
            buffer[start + n] += _sample(style, frequency, n / rate, length, phases)
        offset_ms += duration

    peak = max(max(buffer), -min(buffer)) or 1.0
    scale = 32767 * cfg.SOUND_VOLUME * style_gain / peak
    samples = [int(max(-32767, min(32767, value * scale))) for value in buffer]

    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    data = stream.getvalue()
    if len(_sound_cache) > 80:
        _sound_cache.clear()
    _sound_cache[key] = data
    return data


# ------------------------------------------------------------ BaseGame
class BaseGame:
    """A két játék közös őse."""

    sound_enabled = cfg.SOUND_ENABLED     # a hang ki-be kapcsolása mindkét játékra érvényes

    def __init__(self, root, score_manager, on_exit):
        self.root = root                          # a főablak
        self.score_manager = score_manager        # a ranglistát és profilt kezelő objektum
        self.on_exit = on_exit                    # ezt hívjuk, ha vissza kell lépni a menübe
        self.frame = tk.Frame(root, bg=cfg.BG)    # a játék saját kerete
        self.timers = []                          # a várakozó időzítők listája
        self.overlay = None                       # az eredménypanel (ha éppen látszik)
        self.overlay_job = None                   # a konfetti időzítője
        self.sound_button = None                  # a hang gomb
        self.side = None                          # a bal oldali sáv
        self.area = None                          # a játéktér (jobb oldal)
        self.bottom = None                        # az oldalsáv alsó része (gombok)
        self.title_label = None                   # a játék címe az oldalsávban
        self.profile_label = None                 # "5. szint · Haladó" felirat
        self.xp_bar = None                        # a tapasztalati pont sávja
        self.fx = None                            # az effekt-sáv a játéktér tetején
        self.pop_token = 0                        # a felugró szövegek azonosítója
        self.toast = None                         # az éppen látszó értesítés
        self.toast_queue = []                     # a várakozó értesítések

    # -------------------------------------------------- a leszármazottak dolga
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
        """Leállítja az időzítőket és a billentyűparancsokat."""
        self.cancel_all()
        for key in ("<Escape>", "<space>", "<Key-m>", "<Key-h>", "<Key-1>", "<Key-2>",
                    "<Key-3>", "<Key-4>"):
            self.root.unbind(key)

    # ------------------------------------------------------------ időzítők
    def later(self, ms, function, *arguments):
        """Ennyi ezredmásodperc múlva meghívja a függvényt."""
        timer = self.root.after(ms, function, *arguments)
        self.timers.append(timer)
        return timer

    def cancel(self, timer):
        """Egyetlen időzítőt megszakít."""
        if timer is None:
            return
        self.root.after_cancel(timer)
        if timer in self.timers:
            self.timers.remove(timer)

    def cancel_all(self):
        """Az összes várakozó időzítőt megszakítja."""
        for timer in self.timers:
            self.root.after_cancel(timer)
        self.timers = []

    # ------------------------------------------------------------ hang
    def play_melody(self, notes, style="bell"):
        """Hangokat játszik egymás után. notes: (frekvencia, hossz ms) párok listája.

        Külön szálon fut, hogy a játék ne akadjon meg. Csak Windowson szól.
        """
        if not BaseGame.sound_enabled or winsound is None:
            return

        def play():
            try:
                winsound.PlaySound(synthesize(notes, style), winsound.SND_MEMORY)
            except Exception:
                pass    # ha a hang nem megy, a játék csendben fut tovább

        threading.Thread(target=play, daemon=True).start()

    def play_tone(self, frequency, duration, style="bell"):
        """Egyetlen hangot játszik le."""
        self.play_melody([(frequency, duration)], style)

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
        """Bal oldalon oldalsáv (cím, profil, számlálók, gombok), jobb oldalon a játéktér.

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
        self.bottom.pack(side="bottom", fill="x", padx=20, pady=(0, 14))

        tk.Label(self.side, text=cfg.APP_NAME.upper(), bg=cfg.PANEL, fg=cfg.ACCENT_HI,
                 font=(cfg.FONT_BOLD, 10), anchor="w").pack(fill="x", padx=22, pady=(16, 0))
        self.title_label = tk.Label(self.side, text=title, bg=cfg.PANEL, fg=cfg.TEXT,
                                    font=(cfg.FONT_BOLD, 20), anchor="w")
        self.title_label.pack(fill="x", padx=22)
        best_label = tk.Label(self.side, bg=cfg.PANEL, fg=cfg.GOLD,
                              font=(cfg.FONT_FAMILY, 11), anchor="w")
        best_label.pack(fill="x", padx=22, pady=(0, 6))

        # a játékos szintje és tapasztalati pontjainak sávja
        self.profile_label = tk.Label(self.side, bg=cfg.PANEL, fg=cfg.MUTED,
                                      font=(cfg.FONT_FAMILY, 9), anchor="w")
        self.profile_label.pack(fill="x", padx=22)
        track = tk.Frame(self.side, bg=cfg.PANEL_HI, height=4)
        track.pack(fill="x", padx=22, pady=(3, 10))
        self.xp_bar = tk.Frame(track, bg=cfg.ACCENT_HI)
        self.xp_bar.place(x=0, y=0, relheight=1.0, relwidth=0.0)
        self.update_profile()

        # effekt-sáv a játéktér tetején (felugró szövegek: kombó, találat...)
        self.fx = tk.Canvas(self.area, height=56, bg=cfg.BG, highlightthickness=0)
        self.fx.pack(side="top", fill="x")
        return best_label

    def update_profile(self):
        """Frissíti a játékos szintjét és a tapasztalati pontok sávját."""
        level, into, need = self.score_manager.level_progress()
        self.profile_label.config(
            text=f"{level}. szint · {player_title(level)}   ·   {into} / {need} xp")
        self.xp_bar.place_configure(relwidth=min(1.0, into / need))

    def make_chip(self, parent, size=12):
        """Számláló-felirat (sötét doboz)."""
        return tk.Label(parent, bg=cfg.PANEL_HI, fg=cfg.TEXT, font=(cfg.FONT_BOLD, size),
                        padx=14, pady=8, anchor="w")

    def make_choice(self, parent, text, names, command):
        """Választógombok sora (pl. nehézségek). Egy {név: gomb} szótárat ad vissza."""
        tk.Label(parent, text=text, bg=cfg.PANEL, fg=cfg.MUTED,
                 font=(cfg.FONT_FAMILY, 10), anchor="w").pack(fill="x", pady=(8, 3))
        group = tk.Frame(parent, bg=cfg.PANEL_HI, padx=3, pady=3)
        group.pack(fill="x")
        buttons = {}
        for name in names:
            button = styled_button(group, name, lambda n=name: command(n),
                                   font_size=10, padx=6, pady=5)
            button.pack(side="left", expand=True, fill="x")
            buttons[name] = button
        return buttons

    def make_tile(self, parent, size, command, row, column):
        """Egy négyzet alakú gombot (tk.Button) tesz a rácsba. A gombot adja vissza.

        A gomb egy négyzet alakú keretben (cell) van, így a mérete, a szélessége és
        a helye is állítható (átméretezés, kártyafordítás, rázkódás).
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
        height = max(self.area.winfo_height() - 56, 300)       # az effekt-sáv helyét levonjuk
        size = min((width - 60) // cols, (height - 40) // rows) - 12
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
        styled_button(grid, "Új játék", self.new_game, primary=True, pady=8).grid(
            row=0, column=0, columnspan=2, sticky="ew", pady=2)
        styled_button(grid, "Ranglista", lambda: self.show_scores(self.category()),
                      pady=8).grid(row=1, column=0, sticky="ew", padx=(0, 3), pady=2)
        self.sound_button = styled_button(grid, self.sound_text(), self.change_sound, pady=8)
        self.sound_button.grid(row=1, column=1, sticky="ew", padx=(3, 0), pady=2)
        styled_button(grid, "Vissza a menübe", self.back_to_menu, pady=8).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=2)
        tk.Label(self.bottom, text=hint, bg=cfg.PANEL, fg=cfg.MUTED, justify="left",
                 wraplength=280, font=(cfg.FONT_FAMILY, 9)).pack(anchor="w", pady=(6, 0))

    def set_keys(self):
        """Billentyűk: Esc = menü, szóköz = új játék, M = hang."""
        self.root.bind("<Escape>", lambda event: self.back_to_menu())
        self.root.bind("<space>", lambda event: self.new_game())
        self.root.bind("<Key-m>", lambda event: self.change_sound())

    # ------------------------------------------------------------ effektek
    def show_banner(self, text, color):
        """Az effekt-sávban mozdulatlanul megjeleníti a szöveget."""
        self.pop_token += 1
        self.fx.delete("all")
        width = max(self.fx.winfo_width(), 300)
        self.fx.create_text(width // 2, 28, text=text, fill=color, font=(cfg.FONT_BOLD, 18))

    def pop_text(self, text, color):
        """Az effekt-sávban felugró, majd elhalványuló szöveg (pl. KOMBÓ ×3!)."""
        self.pop_token += 1
        self.pop_step(text, color, 0, self.pop_token)

    def pop_step(self, text, color, step, token):
        """A felugró szöveg egy animációs lépése."""
        if token != self.pop_token:
            return                                   # közben újabb szöveg jött
        self.fx.delete("all")
        if step > 22:
            return
        size = 17 + min(step, 5) * 2 if step < 7 else 25 - min(step - 6, 5)
        fade = 0.0 if step < 12 else (step - 12) / 10
        width = max(self.fx.winfo_width(), 300)
        self.fx.create_text(width // 2, 28, text=text, fill=mix_color(color, cfg.BG, fade),
                            font=(cfg.FONT_BOLD, size))
        self.later(32, self.pop_step, text, color, step + 1, token)

    def show_toast(self, text, color=cfg.GOLD):
        """Értesítést jelenít meg a játéktér tetején (több értesítés sorban követi egymást)."""
        self.toast_queue.append((text, color))
        if self.toast is None:
            self.next_toast()

    def next_toast(self):
        """A következő várakozó értesítés megjelenítése."""
        if not self.toast_queue:
            return
        text, color = self.toast_queue.pop(0)
        box = tk.Frame(self.area, bg=cfg.PANEL_HI, padx=20, pady=9,
                       highlightbackground=color, highlightthickness=2)
        tk.Label(box, text=text, bg=cfg.PANEL_HI, fg=color, font=(cfg.FONT_BOLD, 13)).pack()
        box.place(relx=0.5, y=62, anchor="n")
        box.lift()
        self.toast = box
        self.later(2600, self.end_toast)

    def end_toast(self):
        """Eltünteti az értesítést, és jöhet a következő."""
        if self.toast is not None:
            self.toast.destroy()
            self.toast = None
        self.next_toast()

    def reset_effects(self):
        """Új játék előtt letörli az effekteket és az értesítéseket."""
        self.pop_token += 1
        if self.fx is not None:
            self.fx.delete("all")
        if self.toast is not None:
            self.toast.destroy()
            self.toast = None
        self.toast_queue = []

    # ------------------------------------------------------------ jutalmak
    def give_xp(self, amount):
        """Tapasztalati pontot ad; szintlépésnél értesítést és hangot ad."""
        old_level, new_level = self.score_manager.add_xp(amount)
        self.update_profile()
        if new_level > old_level:
            self.show_toast(f"Szintlépés! {new_level}. szint · {player_title(new_level)}",
                            cfg.ACCENT_HI)
            self.play_melody([(523, 110), (659, 110), (784, 110), (1047, 380)])
            if new_level >= 5:
                self.give_achievement("level5")

    def give_achievement(self, key):
        """Megszerez egy eredményt (ha még nincs meg): értesítés, hang, tapasztalati pont."""
        if not self.score_manager.unlock(key):
            return False
        self.show_toast("Új eredmény: " + cfg.ACHIEVEMENT_NAMES[key], cfg.GOLD)
        self.play_melody([(784, 90), (988, 90), (1319, 320)])
        self.give_xp(cfg.ACHIEVEMENT_XP)
        return True

    # ------------------------------------------------------------ eredménypanel
    def show_overlay(self, title, lines, highlight="", stars=""):
        """A játéktér közepére eredménypanelt tesz. A sorok feliratainak listáját adja vissza."""
        self.hide_overlay()
        box = tk.Frame(self.area, bg=cfg.PANEL, padx=40, pady=18,
                       highlightbackground=cfg.BORDER, highlightthickness=1)
        banner = tk.Canvas(box, width=380, height=78, bg=cfg.PANEL, highlightthickness=0)
        banner.pack()
        banner.create_text(190, 39, text=title, fill=cfg.TEXT,
                           font=(cfg.FONT_BOLD, 26), tags="title")
        if stars:
            tk.Label(box, text=stars, bg=cfg.PANEL, fg=cfg.GOLD,
                     font=(cfg.SYMBOL_FONT, 28)).pack()
        if highlight:
            tk.Label(box, text=f"  {highlight}  ", bg=cfg.SUCCESS, fg=cfg.BG, pady=2,
                     font=(cfg.FONT_BOLD, 12)).pack(pady=(6, 0))
        labels = []
        for number, line in enumerate(lines):
            color = cfg.TEXT if number == 0 else cfg.MUTED
            size = 18 if number == 0 else 12
            label = tk.Label(box, text=line, bg=cfg.PANEL, fg=color,
                             font=(cfg.FONT_BOLD if number == 0 else cfg.FONT_FAMILY, size))
            label.pack(pady=(6, 0))
            labels.append(label)
        buttons = tk.Frame(box, bg=cfg.PANEL)
        buttons.pack(pady=(18, 2))
        styled_button(buttons, "Új játék", self.new_game, primary=True).pack(side="left", padx=6)
        styled_button(buttons, "Főmenü", self.back_to_menu).pack(side="left", padx=6)
        box.place(relx=0.5, rely=0.5, anchor="center")
        box.lift()
        self.overlay = box
        self.start_confetti(banner)
        return labels

    def start_confetti(self, canvas):
        """Konfettieső a cím mögött (néhány másodpercig)."""
        colors = [bright for _normal, bright in cfg.SIMON_COLORS] + [cfg.ACCENT_HI, "#ffffff"]
        particles = []
        for _ in range(46):
            size = random.randint(4, 8)
            particles.append({
                "x": random.uniform(0, 380), "y": random.uniform(-90, 0),
                "vx": random.uniform(-1.2, 1.2), "vy": random.uniform(1.8, 4.6), "size": size,
                "item": canvas.create_rectangle(0, 0, size, size, fill=random.choice(colors),
                                                outline="", tags="confetti"),
            })
        canvas.tag_raise("title")
        self.confetti_step(canvas, particles, 0)

    def confetti_step(self, canvas, particles, frame):
        """A konfettik egy animációs lépése."""
        if self.overlay is None:
            return
        if frame >= 130:                       # kb. 4 másodperc után eltűnik
            canvas.delete("confetti")
            return
        for p in particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            if p["y"] > 84 and frame < 90:    # lent kiesik, fent újra megjelenik
                p["y"] = random.uniform(-30, 0)
                p["x"] = random.uniform(0, 380)
            canvas.coords(p["item"], p["x"], p["y"], p["x"] + p["size"], p["y"] + p["size"] * 1.5)
        self.overlay_job = self.later(30, self.confetti_step, canvas, particles, frame + 1)

    def count_up(self, label, target, template, step=0):
        """A feliratban 0-ról felszámolja a számot a célig (pl. a pontszámot)."""
        value = int(target * ease_out(step / 28))
        label.config(text=template.format(value).replace(",", " "))
        if step < 28:
            self.later(25, self.count_up, label, target, template, step + 1)

    def hide_overlay(self):
        """Eltünteti az eredménypanelt."""
        self.cancel(self.overlay_job)
        self.overlay_job = None
        if self.overlay is not None:
            self.overlay.destroy()
            self.overlay = None

    # ------------------------------------------------------------ ranglista
    def show_scores(self, category):
        """Felugró ablakban megmutatja az adott kategória top 5 eredményét."""
        window = tk.Toplevel(self.root)
        window.title("Ranglista")
        window.configure(bg=cfg.BG, padx=40, pady=24)
        window.resizable(False, False)

        mode, _, level = category.partition("_")
        mode_name = "Kártyapár-kereső" if mode == "memory" else "Színsorozat"
        tk.Label(window, text="Ranglista", bg=cfg.BG, fg=cfg.TEXT,
                 font=(cfg.FONT_BOLD, 22)).pack()
        tk.Label(window, text=f"{mode_name} – {level}", bg=cfg.BG, fg=cfg.ACCENT_HI,
                 font=(cfg.FONT_FAMILY, 12)).pack(pady=(0, 10))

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

        points = self.score_manager.get_points(category)
        if points:
            tk.Label(window, text=f"Legjobb pontszám: {points:,}".replace(",", " "),
                     bg=cfg.BG, fg=cfg.GOLD, font=(cfg.FONT_BOLD, 12)).pack(pady=(12, 0))

        styled_button(window, "Bezárás", window.destroy).pack(pady=(16, 0))
        window.bind("<Escape>", lambda event: window.destroy())

    # ------------------------------------------------------------ visszalépés
    def back_to_menu(self):
        """Leállítja a játékot, bezárja a keretét, és visszalép a főmenübe."""
        self.stop()
        self.frame.destroy()
        self.on_exit()
