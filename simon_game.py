"""simon_game.py - a SimonGame osztály: a színsorozat-játék."""
import random
import tkinter as tk

import settings as cfg
from base_game import BaseGame, get_rank, mix_color, set_button_state


class SimonGame(BaseGame):
    """Simon: a program felvillant egy színsorozatot, a játékosnak vissza kell játszania.

    Minden helyes kör után a sorozat eggyel hosszabb lesz. Az első hibáig tart.
    """

    def __init__(self, root, score_manager, on_exit):
        super().__init__(root, score_manager, on_exit)
        self.speed = "Normál"               # a kiválasztott sebesség
        self.sequence = []                  # a megjegyzendő színek (0-3) sorrendben
        self.player_pos = 0                 # a játékos hányadiknál tart
        self.level = 0                      # az aktuális kör (= a sorozat hossza)
        self.accepting_input = False        # nyomhat-e most a játékos
        self.buttons = []                   # a négy színes gomb (tk.Button)
        self.level_label = None             # a szintet kiíró felirat
        self.status_label = None            # az üzenet ("Figyelj!", "Te jössz!")
        # ----- extrák
        self.flash_ms = 480                 # ennyi ideig világít egy szín
        self.score = 0                      # a pontszám
        self.best_level = 0                 # a rekord szintje a játék kezdetén
        self.record_announced = False       # jeleztük-e már, hogy rekordot döntünk
        self.dots_label = None              # a haladást mutató pontok
        self.best_label = None
        self.score_label = None
        self.speed_label = None
        self.speed_buttons = {}
        self.board_frame = None

    def start(self):
        """Felépíti a felületet (build_ui), majd elindítja az első játékot (new_game)."""
        self.frame.pack(fill="both", expand=True)
        self.set_keys()
        for index in range(4):                          # az 1-4 billentyűk a színeknek
            self.root.bind(f"<Key-{index + 1}>", lambda event, i=index: self.on_color_click(i))
        self.build_ui()
        self.new_game()

    def build_ui(self):
        """Létrehozza a feliratokat, a sebességválasztót és a négy színes gombot."""
        self.best_label = self.make_layout("Színsorozat")

        self.score_label = self.make_chip(self.side, 16)
        self.score_label.pack(fill="x", padx=20)
        self.level_label = self.make_chip(self.side)
        self.level_label.pack(fill="x", padx=20, pady=(6, 0))
        self.status_label = tk.Label(self.side, bg=cfg.PANEL, anchor="w",
                                     font=(cfg.FONT_BOLD, 20))
        self.status_label.pack(fill="x", padx=22, pady=(14, 0))
        self.dots_label = tk.Label(self.side, bg=cfg.PANEL, fg=cfg.MUTED, anchor="w",
                                   justify="left", wraplength=280, font=(cfg.SYMBOL_FONT, 12))
        self.dots_label.pack(fill="x", padx=22, pady=(4, 0))

        options = tk.Frame(self.side, bg=cfg.PANEL)
        options.pack(fill="x", padx=20)
        self.speed_buttons = self.make_choice(options, "Sebesség", cfg.SIMON_SPEEDS,
                                              self.change_speed)
        self.speed_label = tk.Label(options, bg=cfg.PANEL, fg=cfg.MUTED, anchor="w",
                                    justify="left", wraplength=290, font=(cfg.FONT_FAMILY, 9))
        self.speed_label.pack(fill="x", pady=(4, 0))

        # a négy színes gomb 2x2-es rácsban a játéktér közepén
        self.board_frame = tk.Frame(self.area, bg=cfg.BG)
        self.board_frame.place(relx=0.5, rely=0.55, anchor="center")
        self.buttons = []
        for index in range(4):
            button = self.make_tile(self.board_frame, 150,
                                    lambda i=index: self.on_color_click(i), index // 2, index % 2)
            button.config(text=str(index + 1))
            self.buttons.append(button)
            self.draw_button(index, False)
        self.area.bind("<Configure>", self.on_resize)
        self.on_resize(None)

        self.make_buttons("Esc: menü  ·  Szóköz: új játék  ·  1-4: színek  ·  M: hang  ·  "
                          "F11: teljes képernyő")

    def on_resize(self, event):
        """Ha változik az ablak mérete, a színes gombok is követik (négyzetek maradnak)."""
        if self.buttons:
            self.fit_tiles(self.buttons, 2, 2, cfg.FONT_FAMILY, 0.2)

    def new_game(self):
        """Kiüríti a sorozatot, nullázza a szintet, és elindítja az első kört."""
        self.cancel_all()
        self.hide_overlay()
        self.reset_effects()
        self.sequence = []
        self.player_pos = 0
        self.level = 0
        self.score = 0
        self.accepting_input = False
        self.record_announced = False
        best = self.score_manager.get_best(self.category())
        self.best_level = best["level"] if best else 0
        for name, button in self.speed_buttons.items():
            set_button_state(button, name == self.speed)
        for index in range(4):
            self.draw_button(index, False)
        self.speed_label.config(text=self.speed_text())
        self.update_labels()
        self.update_best_label()
        self.dots_label.config(text="")
        self.status_label.config(text="Készülj!", fg=cfg.ACCENT_HI)
        self.show_banner("Készülj!", cfg.ACCENT_HI)
        self.later(700, self.next_round)

    def speed_text(self):
        """A kiválasztott sebesség részletei: ebből látszik, mennyire nehéz."""
        flash, gap = cfg.SIMON_SPEEDS[self.speed]
        info = cfg.SIMON_INFO[self.speed]
        return (f"{info['label']} · villanás {flash} ms, szünet {gap} ms\n"
                f"Körönként gyorsul · pont- és xp-szorzó: ×{info['xp']}")

    def update_labels(self):
        """Kiírja a pontszámot és a szintet."""
        self.score_label.config(text=f"Pontszám   {self.score:,}".replace(",", " "))
        if self.level == 0:
            self.level_label.config(text="Szint  0")
        else:
            self.level_label.config(text=f"Szint  {self.level}  ·  {get_rank(self.level)}")

    def next_round(self):
        """Új véletlen színt tesz a sorozat végére, és lejátssza az egészet."""
        self.sequence.append(random.randrange(4))
        self.level += 1
        self.player_pos = 0
        self.update_labels()
        if self.level in (5, 10, 15, 20):               # mérföldkövek
            self.pop_text(f"{self.level}. SZINT!", cfg.GOLD)
            self.play_melody([(659, 90), (784, 90), (988, 90), (1319, 300)])
        self.play_sequence()

    def play_sequence(self):
        """Letiltja a bevitelt, egymás után felvillantja a színeket, a végén engedélyezi a bevitelt."""
        self.accepting_input = False
        self.status_label.config(text="Figyelj!", fg=cfg.ACCENT_HI)
        self.update_dots()

        flash_ms, gap_ms = cfg.SIMON_SPEEDS[self.speed]
        faster = (self.level - 1) * cfg.SIMON_SPEEDUP           # körönként gyorsul
        self.flash_ms = max(cfg.SIMON_MIN_FLASH, flash_ms - faster)
        gap_ms = max(70, gap_ms - faster // 2)

        wait = 500
        for color in self.sequence:
            self.later(wait, self.flash, color)
            wait += self.flash_ms + gap_ms
        self.later(wait, self.enable_input)

    def enable_input(self):
        """A lejátszás után a játékos nyomhat."""
        self.accepting_input = True
        self.status_label.config(text="Te jössz!", fg=cfg.SUCCESS)

    def update_dots(self):
        """Pontokkal mutatja, hol tart a játékos (● kész, ○ hátra van)."""
        total = len(self.sequence)
        if total > 16:
            self.dots_label.config(text=f"{self.player_pos} / {total}")
        else:
            self.dots_label.config(text="● " * self.player_pos + "○ " * (total - self.player_pos))

    def flash(self, index):
        """Rövid időre felvillantja a gombot (világosabb szín), majd visszaállítja."""
        self.draw_button(index, True)
        self.play_tone(cfg.SIMON_TONES[index], self.flash_ms, "organ")
        self.later(self.flash_ms, self.draw_button, index, False)

    def draw_button(self, index, lit):
        """Beállítja a gomb színét (lit=True: éppen világít)."""
        normal, bright = cfg.SIMON_COLORS[index]
        if lit:
            back, text_color, border = bright, cfg.BG, "#ffffff"
        else:
            back = normal
            text_color = mix_color(normal, "#ffffff", 0.35)
            border = mix_color(normal, "#000000", 0.3)
        self.buttons[index].config(bg=back, activebackground=back, fg=text_color,
                                   activeforeground=text_color, highlightbackground=border,
                                   highlightcolor=border)

    def on_color_click(self, index):
        """A játékos megnyomott egy színt."""
        if not self.accepting_input:
            return
        self.flash(index)
        self.check_input(index)

    def check_input(self, index):
        """Megnézi, hogy a nyomott szín jó-e."""
        if index != self.sequence[self.player_pos]:
            self.game_over()
            return
        self.player_pos += 1
        self.update_dots()
        if self.player_pos == len(self.sequence):       # az egész sorozatot eltalálta
            self.accepting_input = False
            points = int(self.level * cfg.SIMON_ROUND_POINTS * cfg.SIMON_INFO[self.speed]["xp"])
            self.score += points
            self.update_labels()
            praise = random.choice(["Helyes!", "Szép!", "Ügyes!", "Tovább!"])
            self.status_label.config(text=praise, fg=cfg.SUCCESS)
            self.pop_text(f"{praise}    +{points}", cfg.SUCCESS)
            self.later(250, self.play_melody, [(784, 100), (1047, 200)])
            if self.best_level and self.level > self.best_level and not self.record_announced:
                self.record_announced = True            # átléptük a rekordot: ezt jelezzük
                self.show_toast("Új rekord úton!", cfg.GOLD)
            self.later(1000, self.next_round)

    def game_over(self):
        """Hiba: elmenti az elért szintet, megmutatja a helyes színt és az eredményt."""
        self.accepting_input = False
        completed = self.level - 1                      # ennyi kört teljesített
        self.status_label.config(text="Hibás szín!", fg=cfg.DANGER)
        self.pop_text("Hibás szín!", cfg.DANGER)
        self.play_melody([(180, 300), (130, 450)], "buzz")
        self.later(600, self.flash, self.sequence[self.player_pos])    # megmutatja a jó színt

        manager = self.score_manager
        old_best = manager.get_best(self.category())
        record = manager.add_simon_score(self.speed, completed)
        points_record = manager.add_points(self.category(), self.score)
        manager.add_stat("games")
        manager.add_stat("simon_games")
        manager.add_stat("rounds", completed)

        # tapasztalati pont
        mult = cfg.SIMON_INFO[self.speed]["xp"]
        xp = int((completed * 6 + self.score // 30) * mult)
        if record or points_record:
            xp += cfg.XP_RECORD_BONUS
        self.give_xp(xp)

        # eredmények
        earned = []
        for needed, key in ((5, "simon5"), (10, "simon10"), (15, "simon15")):
            if completed >= needed:
                earned.append(key)
        if self.speed == "Gyors" and completed >= 8:
            earned.append("simon_fast")
        if manager.get_profile()["games"] >= 25:
            earned.append("marathon")
        for key in earned:
            self.give_achievement(key)

        lines = ["0 pont",
                 f"Elért szint: {completed}  ·  {get_rank(completed)}",
                 f"{self.speed}  ·  {cfg.SIMON_INFO[self.speed]['label']}",
                 f"+{xp} xp"]
        if not record and old_best is not None:
            missing = old_best["level"] - completed + 1
            lines.append(f"A rekordod {old_best['level']}. szint – még {missing} kör kell hozzá!")
        if record:
            highlight = "Új rekord!"
        elif points_record:
            highlight = "Új pontrekord!"
        else:
            highlight = ""
        self.later(1500, self.show_result, lines, highlight, self.score)
        self.update_best_label()
        self.update_profile()

    def show_result(self, lines, highlight, score):
        """Az eredménypanel megjelenítése (a jó szín megmutatása után)."""
        labels = self.show_overlay("Játék vége", lines, highlight)
        self.count_up(labels[0], score, "{:,} pont")

    def stop(self):
        """Megszakítja a folyamatban lévő időzített lépéseket (after_cancel)."""
        self.accepting_input = False
        super().stop()

    # ------------------------------------------------------------ kis segédek
    def category(self):
        """A ranglista kategóriája az aktuális sebességhez."""
        return "simon_" + self.speed

    def change_speed(self, name):
        """Sebesség váltása (új játék indul)."""
        self.speed = name
        self.new_game()

    def update_best_label(self):
        """Kiírja az aktuális sebesség rekordját."""
        best = self.score_manager.get_best(self.category())
        self.best_label.config(text=f"Rekord: {best['level']}. szint" if best else "Rekord: –")
