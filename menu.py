"""menu.py - a MainMenu osztály: a főmenü, innen indítjuk a játékokat."""
import random
import tkinter as tk

import settings as cfg
from base_game import format_time, get_rank, styled_button
from memory_game import MemoryGame
from simon_game import SimonGame


class MainMenu:
    """A főmenü: két játék közül lehet választani, és látszanak a rekordok."""

    def __init__(self, root, score_manager):
        self.root = root
        self.score_manager = score_manager
        self.frame = None               # a menü kerete
        self.current_game = None        # az éppen futó játék (None, ha a menü látszik)
        # ----- extrák (teljes képernyő, átméretezés)
        self.fullscreen = False         # teljes képernyős-e az ablak
        self.scale = 1.0                # a menü nagyítása (nagy ablaknál nagyobb a menü)
        self.resize_job = None          # az átméretezés-figyelő időzítője
        root.bind("<F11>", lambda event: self.toggle_fullscreen())
        root.bind("<Configure>", self.on_resize)
        self.show()

    def show(self):
        """Felépíti és megjeleníti a menüt: gomb a két játéknak és a kilépésnek."""
        self.scale = self.get_scale()
        s = self.scale
        if self.frame is not None:
            self.frame.destroy()
        self.frame = tk.Frame(self.root, bg=cfg.BG)
        self.frame.pack(fill="both", expand=True)

        # a tartalom az ablak közepén áll
        center = tk.Frame(self.frame, bg=cfg.BG)
        center.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(center, text=cfg.APP_NAME, bg=cfg.BG, fg=cfg.TEXT,
                 font=(cfg.FONT_LIGHT, int(58 * s))).pack()
        tk.Label(center, text="Memóriajátékok", bg=cfg.BG, fg=cfg.MUTED,
                 font=(cfg.FONT_FAMILY, int(14 * s))).pack()
        tk.Frame(center, bg=cfg.ACCENT, width=int(48 * s), height=3).pack(
            pady=(int(14 * s), int(30 * s)))

        # a két játék kártyája egyforma széles (uniform) és egyforma magas (sticky)
        cards = tk.Frame(center, bg=cfg.BG)
        cards.pack()
        cards.columnconfigure(0, weight=1, uniform="kartya")
        cards.columnconfigure(1, weight=1, uniform="kartya")

        memory_lines = []
        for name in cfg.DIFFICULTIES:
            best = self.score_manager.get_best("memory_" + name)
            result = "–"
            if best:
                result = f"{best['moves']} lépés · {format_time(best['seconds'])}"
            memory_lines.append(f"{name}:  {result}")
        self.build_panel(cards, 0, "memory", "Kártyapár-kereső",
                         "Fordíts fel két kártyát, és találd meg az összes párt "
                         "minél kevesebb lépésből!", memory_lines, MemoryGame)

        simon_lines = []
        for name in cfg.SIMON_SPEEDS:
            best = self.score_manager.get_best("simon_" + name)
            result = "–"
            if best:
                result = f"{best['level']}. szint · {get_rank(best['level'])}"
            simon_lines.append(f"{name}:  {result}")
        self.build_panel(cards, 1, "simon", "Színsorozat",
                         "Jegyezd meg a felvillanó színeket, és játszd vissza őket – "
                         "minden kör eggyel hosszabb!", simon_lines, SimonGame)

        footer = tk.Frame(center, bg=cfg.BG)
        footer.pack(pady=(int(26 * s), 0))
        styled_button(footer, "Teljes képernyő (F11)", self.toggle_fullscreen,
                      font_size=int(10 * s)).pack(side="left", padx=5)
        styled_button(footer, "Kilépés", self.quit, font_size=int(10 * s)).pack(side="left", padx=5)
        tk.Label(center, text=random.choice(cfg.TIPS), bg=cfg.BG, fg=cfg.MUTED,
                 font=(cfg.FONT_FAMILY, int(10 * s))).pack(pady=(int(16 * s), 0))

    def build_panel(self, parent, column, kind, title, description, best_lines, game_class):
        """Egy játék kártyáját építi fel: ikon, cím, leírás, rekordok, indítógomb."""
        s = self.scale
        panel = tk.Frame(parent, bg=cfg.PANEL, padx=int(30 * s), pady=int(26 * s),
                         highlightthickness=1, highlightbackground=cfg.BORDER)
        panel.grid(row=0, column=column, sticky="nsew", padx=int(12 * s))

        # kis ikon: a két játéknál ugyanakkora a rajzvászon
        icon_w, icon_h, box = int(200 * s), int(56 * s), int(44 * s)
        icon = tk.Canvas(panel, width=icon_w, height=icon_h, bg=cfg.PANEL, highlightthickness=0)
        icon.pack()
        count = 3 if kind == "memory" else 4
        gap = int(10 * s)
        x = (icon_w - count * box - (count - 1) * gap) // 2
        for i in range(count):
            y = (icon_h - box) // 2
            if kind == "memory":
                icon.create_rectangle(x, y, x + box, y + box, fill=cfg.CARD_FACE, outline="")
                icon.create_text(x + box // 2, y + box // 2, text=["★", "♥", "♪"][i],
                                 fill=cfg.SYMBOL_COLORS[[0, 1, 5][i]],
                                 font=(cfg.SYMBOL_FONT, int(18 * s), "bold"))
            else:
                icon.create_rectangle(x, y, x + box, y + box,
                                      fill=cfg.SIMON_COLORS[i][1], outline="")
            x += box + gap

        tk.Label(panel, text=title, bg=cfg.PANEL, fg=cfg.TEXT,
                 font=(cfg.FONT_BOLD, int(18 * s))).pack(pady=(int(14 * s), 0))
        tk.Label(panel, text=description, bg=cfg.PANEL, fg=cfg.MUTED, wraplength=int(300 * s),
                 height=3, font=(cfg.FONT_FAMILY, int(11 * s))).pack(pady=(int(8 * s), int(14 * s)))
        tk.Label(panel, text="LEGJOBB EREDMÉNYEK", bg=cfg.PANEL, fg=cfg.ACCENT_HI,
                 font=(cfg.FONT_BOLD, int(9 * s))).pack()
        for line in best_lines:
            tk.Label(panel, text=line, bg=cfg.PANEL, fg=cfg.TEXT,
                     font=(cfg.FONT_FAMILY, int(10 * s))).pack(pady=1)
        styled_button(panel, "Játék indítása", lambda: self.start_game(game_class),
                      primary=True, font_size=int(12 * s), pady=int(10 * s)).pack(
            side="bottom", fill="x", pady=(int(22 * s), 0))

    def start_game(self, game_class):
        """Elrejti a menüt, létrehozza és elindítja a kiválasztott játékot."""
        self.frame.pack_forget()
        self.current_game = game_class(self.root, self.score_manager, self.return_to_menu)
        self.current_game.start()

    def return_to_menu(self):
        """A játék után újra megjeleníti a menüt (friss rekordokkal)."""
        self.current_game = None
        self.show()

    def quit(self):
        """Bezárja a programot."""
        self.root.destroy()

    # ------------------------------------------------------------ teljes képernyő
    def toggle_fullscreen(self):
        """Teljes képernyőre vált, vagy vissza az ablakos módba (F11)."""
        self.fullscreen = not self.fullscreen
        self.root.attributes("-fullscreen", self.fullscreen)

    def get_scale(self):
        """Hányszor nagyobb az ablak az alap méretnél (1.0 és 1.7 között)."""
        scale = min(self.root.winfo_width() / cfg.WINDOW_WIDTH,
                    self.root.winfo_height() / cfg.WINDOW_HEIGHT)
        return max(1.0, min(scale, 1.7))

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
