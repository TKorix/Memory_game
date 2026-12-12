"""menu.py - a MainMenu osztály: a főmenü, innen indítjuk a játékokat."""
import random
import tkinter as tk
from datetime import date

import settings as cfg
from base_game import format_time, get_rank, mix_color, player_title, styled_button
from memory_game import MemoryGame
from simon_game import SimonGame


class MainMenu:
    """A főmenü: játékok, napi kihívás, profil. A háttérben színes pontok lebegnek."""

    def __init__(self, root, score_manager):
        self.root = root
        self.score_manager = score_manager
        self.frame = None               # a menü kerete
        self.current_game = None        # az éppen futó játék (None, ha a menü látszik)
        # ----- extrák (teljes képernyő, átméretezés, animált háttér)
        self.fullscreen = False         # teljes képernyős-e az ablak
        self.scale = 1.0                # a menü nagyítása (nagy ablaknál nagyobb a menü)
        self.resize_job = None          # az átméretezés-figyelő időzítője
        self.bg_canvas = None           # a háttér vászna
        self.bg_job = None              # a háttéranimáció időzítője
        self.particles = []             # a lebegő pontok
        root.bind("<F11>", lambda event: self.toggle_fullscreen())
        root.bind("<Configure>", self.on_resize)
        self.show()

    def show(self):
        """Felépíti és megjeleníti a menüt: gomb a két játéknak, a napi kihívásnak és a kilépésnek."""
        self.stop_background()
        self.scale = self.get_scale()
        s = self.scale
        if self.frame is not None:
            self.frame.destroy()
        self.frame = tk.Frame(self.root, bg=cfg.BG)
        self.frame.pack(fill="both", expand=True)

        # animált háttér
        self.bg_canvas = tk.Canvas(self.frame, bg=cfg.BG, highlightthickness=0)
        self.bg_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.make_particles()
        self.animate_background()

        # a tartalom az ablak közepén áll
        center = tk.Frame(self.frame, bg=cfg.BG)
        center.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(center, text=cfg.APP_NAME, bg=cfg.BG, fg=cfg.TEXT,
                 font=(cfg.FONT_LIGHT, int(54 * s))).pack()
        tk.Label(center, text="Memóriajátékok", bg=cfg.BG, fg=cfg.MUTED,
                 font=(cfg.FONT_FAMILY, int(13 * s))).pack()
        tk.Frame(center, bg=cfg.ACCENT, width=int(48 * s), height=3).pack(
            pady=(int(10 * s), int(16 * s)))

        self.build_profile_card(center)

        # a három kártya egyforma széles (uniform) és egyforma magas (sticky)
        cards = tk.Frame(center, bg=cfg.BG)
        cards.pack(pady=(int(16 * s), 0))
        for column in range(3):
            cards.columnconfigure(column, weight=1, uniform="kartya")

        memory_lines = []
        for name in cfg.DIFFICULTIES:
            best = self.score_manager.get_best("memory_" + name)
            result = "–"
            if best:
                result = f"{best['moves']} lépés · {format_time(best['seconds'])}"
            memory_lines.append(f"{name}:  {result}")
        self.build_panel(cards, 0, "memory", "Kártyapár-kereső",
                         "Találd meg az összes párt minél kevesebb lépésből! Kombókkal, "
                         "csillagokkal.", memory_lines, "Játék indítása",
                         lambda: self.start_game(MemoryGame))

        simon_lines = []
        for name in cfg.SIMON_SPEEDS:
            best = self.score_manager.get_best("simon_" + name)
            result = "–"
            if best:
                result = f"{best['level']}. szint · {get_rank(best['level'])}"
            simon_lines.append(f"{name}:  {result}")
        self.build_panel(cards, 1, "simon", "Színsorozat",
                         "Jegyezd meg a felvillanó színeket, és játszd vissza őket – "
                         "minden kör eggyel hosszabb!", simon_lines, "Játék indítása",
                         lambda: self.start_game(SimonGame))

        today = self.today()
        result = self.score_manager.daily_result(today)
        streak = self.score_manager.current_streak(today)
        if result:
            done = f"Ma kész: {result['moves']} lépés · {format_time(result['seconds'])}"
        else:
            done = "Ma még nem játszottad"
        self.build_panel(cards, 2, "daily", "Napi kihívás",
                         "Minden nap egy új pálya, mindenkinek ugyanaz. Játssz minden "
                         "nap a sorozatért és dupla tapasztalatért!",
                         ["Mai pálya: Közepes · 8 pár", done, f"Napi sorozat: {streak} nap"],
                         "Mai kihívás", self.start_daily)

        footer = tk.Frame(center, bg=cfg.BG)
        footer.pack(pady=(int(18 * s), 0))
        styled_button(footer, "Profil és eredmények", self.show_profile,
                      font_size=int(10 * s)).pack(side="left", padx=5)
        styled_button(footer, "Teljes képernyő (F11)", self.toggle_fullscreen,
                      font_size=int(10 * s)).pack(side="left", padx=5)
        styled_button(footer, "Kilépés", self.quit, font_size=int(10 * s)).pack(side="left", padx=5)
        tk.Label(center, text=random.choice(cfg.TIPS), bg=cfg.BG, fg=cfg.MUTED,
                 font=(cfg.FONT_FAMILY, int(10 * s))).pack(pady=(int(12 * s), 0))

    def today(self):
        """A mai dátum ÉÉÉÉ-HH-NN alakban."""
        return date.today().isoformat()

    def build_profile_card(self, parent):
        """A játékos szintje, tapasztalati pontjai és statisztikája egy sávban."""
        s = self.scale
        level, into, need = self.score_manager.level_progress()
        profile = self.score_manager.get_profile()
        card = tk.Frame(parent, bg=cfg.PANEL, padx=int(18 * s), pady=int(10 * s),
                        highlightthickness=1, highlightbackground=cfg.BORDER)
        card.pack(fill="x")
        tk.Label(card, text=f"{level}", bg=cfg.ACCENT, fg=cfg.TEXT, width=3,
                 font=(cfg.FONT_BOLD, int(18 * s))).pack(side="left")
        middle = tk.Frame(card, bg=cfg.PANEL)
        middle.pack(side="left", fill="x", expand=True, padx=int(14 * s))
        tk.Label(middle, text=f"{player_title(level)}  ·  {into} / {need} xp", bg=cfg.PANEL,
                 fg=cfg.TEXT, anchor="w", font=(cfg.FONT_BOLD, int(11 * s))).pack(fill="x")
        track = tk.Frame(middle, bg=cfg.PANEL_HI, height=6)
        track.pack(fill="x", pady=(int(4 * s), 0))
        bar = tk.Frame(track, bg=cfg.ACCENT_HI)
        bar.place(x=0, y=0, relheight=1.0, relwidth=min(1.0, into / need))
        unlocked = len(self.score_manager.scores.get("achievements", []))
        tk.Label(card, text=f"Játékok: {profile['games']}   ·   Eredmények: "
                            f"{unlocked}/{len(cfg.ACHIEVEMENTS)}",
                 bg=cfg.PANEL, fg=cfg.MUTED, font=(cfg.FONT_FAMILY, int(10 * s))).pack(side="right")

    def build_panel(self, parent, column, kind, title, description, best_lines, button_text,
                    command):
        """Egy kártyát épít fel: ikon, cím, leírás, három sor információ, indítógomb."""
        s = self.scale
        panel = tk.Frame(parent, bg=cfg.PANEL, padx=int(22 * s), pady=int(18 * s),
                         highlightthickness=1, highlightbackground=cfg.BORDER)
        panel.grid(row=0, column=column, sticky="nsew", padx=int(8 * s))

        # kis ikon: mindhárom kártyán ugyanakkora a rajzvászon
        icon_w, icon_h, box = int(190 * s), int(44 * s), int(32 * s)
        icon = tk.Canvas(panel, width=icon_w, height=icon_h, bg=cfg.PANEL, highlightthickness=0)
        icon.pack()
        count = 3 if kind == "memory" else 4 if kind == "simon" else 5
        gap = int(8 * s)
        x = (icon_w - count * box - (count - 1) * gap) // 2
        streak = self.score_manager.current_streak(self.today())
        for i in range(count):
            y = (icon_h - box) // 2
            if kind == "memory":
                icon.create_rectangle(x, y, x + box, y + box, fill=cfg.CARD_FACE, outline="")
                icon.create_text(x + box // 2, y + box // 2, text=["★", "♥", "♪"][i],
                                 fill=cfg.SYMBOL_COLORS[[0, 1, 5][i]],
                                 font=(cfg.SYMBOL_FONT, int(14 * s), "bold"))
            elif kind == "simon":
                icon.create_rectangle(x, y, x + box, y + box,
                                      fill=cfg.SIMON_COLORS[i][1], outline="")
            else:                               # a napi sorozat: ahány nap, annyi arany négyzet
                color = cfg.GOLD if i < min(streak, 5) else cfg.PANEL_HI
                icon.create_rectangle(x, y, x + box, y + box, fill=color, outline="")
            x += box + gap

        tk.Label(panel, text=title, bg=cfg.PANEL, fg=cfg.TEXT,
                 font=(cfg.FONT_BOLD, int(16 * s))).pack(pady=(int(8 * s), 0))
        tk.Label(panel, text=description, bg=cfg.PANEL, fg=cfg.MUTED, wraplength=int(205 * s),
                 height=4, font=(cfg.FONT_FAMILY, int(10 * s))).pack(pady=(int(4 * s), int(8 * s)))
        for line in best_lines:
            tk.Label(panel, text=line, bg=cfg.PANEL, fg=cfg.TEXT,
                     font=(cfg.FONT_FAMILY, int(9 * s))).pack(pady=1)
        styled_button(panel, button_text, command, primary=True, font_size=int(11 * s),
                      pady=int(8 * s)).pack(side="bottom", fill="x", pady=(int(14 * s), 0))

    # ------------------------------------------------------------ játék indítása
    def start_game(self, game_class):
        """Elrejti a menüt, létrehozza és elindítja a kiválasztott játékot."""
        self.open_game(game_class(self.root, self.score_manager, self.return_to_menu))

    def start_daily(self):
        """A napi kihívás indítása: kártyapár-kereső a mai (mindenkinek azonos) pályával."""
        game = MemoryGame(self.root, self.score_manager, self.return_to_menu)
        game.daily = True
        self.open_game(game)

    def open_game(self, game):
        """Leállítja a háttéranimációt, eltünteti a menüt, és elindítja a játékot."""
        self.stop_background()
        self.frame.pack_forget()
        self.current_game = game
        game.start()

    def return_to_menu(self):
        """A játék után újra megjeleníti a menüt (friss rekordokkal)."""
        self.current_game = None
        self.show()

    def quit(self):
        """Bezárja a programot."""
        self.root.destroy()

    # ------------------------------------------------------------ profil és eredmények
    def show_profile(self):
        """Felugró ablakban a játékos statisztikája és az eredmények listája."""
        window = tk.Toplevel(self.root)
        window.title("Profil")
        window.configure(bg=cfg.BG, padx=36, pady=22)
        window.resizable(False, False)

        level, into, need = self.score_manager.level_progress()
        profile = self.score_manager.get_profile()
        tk.Label(window, text="Profil", bg=cfg.BG, fg=cfg.TEXT,
                 font=(cfg.FONT_BOLD, 22)).pack()
        tk.Label(window, text=f"{level}. szint · {player_title(level)}   ({into} / {need} xp)",
                 bg=cfg.BG, fg=cfg.ACCENT_HI, font=(cfg.FONT_BOLD, 12)).pack(pady=(0, 10))
        stats = (f"Játszott játékok: {profile['games']}   ·   Kártyapár-kereső: "
                 f"{profile['memory_games']}   ·   Simon: {profile['simon_games']}\n"
                 f"Megtalált párok: {profile['pairs']}   ·   Simon körök: {profile['rounds']}\n"
                 f"Napi sorozat: {self.score_manager.current_streak(self.today())} nap   ·   "
                 f"legjobb sorozat: {profile['best_streak']} nap")
        tk.Label(window, text=stats, bg=cfg.BG, fg=cfg.MUTED, justify="center",
                 font=(cfg.FONT_FAMILY, 11)).pack(pady=(0, 12))

        tk.Label(window, text="EREDMÉNYEK", bg=cfg.BG, fg=cfg.MUTED,
                 font=(cfg.FONT_BOLD, 9)).pack(anchor="w")
        grid = tk.Frame(window, bg=cfg.BG)
        grid.pack(pady=(4, 0))
        for number, (key, name, text) in enumerate(cfg.ACHIEVEMENTS):
            done = self.score_manager.has_achievement(key)
            row, column = number % 8, number // 8
            box = tk.Frame(grid, bg=cfg.PANEL, padx=10, pady=5)
            box.grid(row=row, column=column, padx=4, pady=3, sticky="ew")
            tk.Label(box, text=("●  " if done else "○  ") + name, bg=cfg.PANEL, anchor="w",
                     fg=cfg.GOLD if done else cfg.MUTED, width=28,
                     font=(cfg.FONT_BOLD, 10)).pack(fill="x")
            tk.Label(box, text=text, bg=cfg.PANEL, fg=cfg.MUTED, anchor="w", wraplength=260,
                     justify="left", height=2, font=(cfg.FONT_FAMILY, 8)).pack(fill="x")
        styled_button(window, "Bezárás", window.destroy).pack(pady=(14, 0))
        window.bind("<Escape>", lambda event: window.destroy())

    # ------------------------------------------------------------ háttéranimáció
    def make_particles(self):
        """Létrehozza a háttérben lebegő színes pontokat."""
        self.particles = []
        colors = [bright for _normal, bright in cfg.SIMON_COLORS] + [cfg.ACCENT_HI]
        for _ in range(38):
            size = random.randint(3, 10)
            x = random.uniform(0, 1000)
            y = random.uniform(0, 720)
            color = mix_color(random.choice(colors), cfg.BG, 0.72)     # halvány színek
            item = self.bg_canvas.create_oval(x, y, x + size, y + size, fill=color, outline="")
            self.particles.append({"item": item, "x": x, "y": y, "size": size,
                                   "vx": random.uniform(-0.3, 0.3),
                                   "vy": random.uniform(-0.7, -0.15)})

    def animate_background(self):
        """A pontok lassan felfelé lebegnek (kb. 25 képkocka másodpercenként)."""
        if self.bg_canvas is None:
            return
        width = max(self.bg_canvas.winfo_width(), 400)
        height = max(self.bg_canvas.winfo_height(), 300)
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            if p["y"] < -12:                    # felül kiment: alul újra megjelenik
                p["y"] = height + 8
                p["x"] = random.uniform(0, width)
            self.bg_canvas.coords(p["item"], p["x"], p["y"], p["x"] + p["size"],
                                  p["y"] + p["size"])
        self.bg_job = self.root.after(40, self.animate_background)

    def stop_background(self):
        """Leállítja a háttéranimációt."""
        if self.bg_job is not None:
            self.root.after_cancel(self.bg_job)
            self.bg_job = None
        self.bg_canvas = None

    # ------------------------------------------------------------ teljes képernyő
    def toggle_fullscreen(self):
        """Teljes képernyőre vált, vagy vissza az ablakos módba (F11)."""
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def get_scale(self):
        """Hányszor nagyobb az ablak az alap méretnél (1.0 és 1.6 között)."""
        scale = min(self.root.winfo_width() / cfg.WINDOW_WIDTH,
                    self.root.winfo_height() / cfg.WINDOW_HEIGHT)
        return max(1.0, min(scale, 1.6))

    def on_resize(self, event):
        """Átméretezéskor (kis várakozás után) újraépíti a menüt a megfelelő nagyításban."""
        if event.widget is not self.root or self.current_game is not None:
            return
        if self.resize_job is not None:
            self.root.after_cancel(self.resize_job)
        self.resize_job = self.root.after(200, self.check_scale)

    def check_scale(self):
        """Ha a nagyítás érdemben változott, újraépíti a menüt."""
        self.resize_job = None
        if self.current_game is None and abs(self.get_scale() - self.scale) > 0.05:
            self.show()
