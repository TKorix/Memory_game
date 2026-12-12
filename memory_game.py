"""memory_game.py - a MemoryGame osztály: a kártyapár-kereső játék."""
import random
import tkinter as tk
from datetime import date

import settings as cfg
from base_game import BaseGame, ease_out, format_time, set_button_state, styled_button
from board import Board


class MemoryGame(BaseGame):
    """Kártyapár-kereső: két kártyát fordítunk fel, ha egyeznek, felfordítva maradnak."""

    def __init__(self, root, score_manager, on_exit):
        super().__init__(root, score_manager, on_exit)
        self.difficulty = "Közepes"     # a kiválasztott nehézségi szint
        self.board = None               # a pálya (Board objektum)
        self.buttons = []               # a kártyák (egy tk.Button = egy kártya)
        self.first_index = None         # az első felfordított kártya sorszáma
        self.locked = False             # igaz, amíg nem lehet kattintani
        self.moves = 0                  # lépések száma
        self.seconds = 0                # eltelt idő
        self.timer_running = False      # megy-e az óra
        self.moves_label = None         # a lépéseket kiíró felirat
        self.time_label = None          # az időt kiíró felirat
        # ----- extrák: játékmenet
        self.theme = "Jelek"            # mi legyen a kártyákon (Jelek / Betűk / Számok)
        self.daily = False              # napi kihívás-e (minden játékosnak ugyanaz a pálya)
        self.streak = 0                 # hány találat volt egymás után (kombó)
        self.best_streak = 0            # a leghosszabb kombó ebben a játékban
        self.mismatches = 0             # hány rossz páros volt
        self.hints_left = 0             # hány segítség maradt
        self.hints_used = 0             # hányat használtunk el
        self.score = 0                  # a pontszám
        self.shown_score = 0            # a kijelzőn látszó (felszámolódó) pontszám
        self.counting = False           # fut-e a pontszám felszámolása
        self.hover = None               # melyik kártya fölött van az egér
        self.dealing = False            # igaz, amíg a kártyák "beúsznak"
        # ----- extrák: felület
        self.board_frame = None
        self.best_label = None
        self.score_label = None
        self.pairs_label = None
        self.progress_bar = None
        self.hint_button = None
        self.diff_label = None
        self.combo_cells = []
        self.level_buttons = {}
        self.theme_buttons = {}

    def start(self):
        """Felépíti a felületet (build_ui), majd elindítja az első játékot (new_game)."""
        self.frame.pack(fill="both", expand=True)
        self.set_keys()
        self.root.bind("<Key-h>", lambda event: self.use_hint())
        self.build_ui()
        self.new_game()

    def build_ui(self):
        """Létrehozza a feliratokat, a gombokat és a kártyák helyét."""
        self.best_label = self.make_layout("Kártyapár-kereső")

        # pontszám (nagy felirat)
        self.score_label = self.make_chip(self.side, 16)
        self.score_label.pack(fill="x", padx=20)

        # lépések és idő
        row = tk.Frame(self.side, bg=cfg.PANEL)
        row.pack(fill="x", padx=20, pady=(6, 0))
        self.moves_label = self.make_chip(row)
        self.moves_label.pack(side="left", fill="x", expand=True, padx=(0, 3))
        self.time_label = self.make_chip(row)
        self.time_label.pack(side="left", fill="x", expand=True, padx=(3, 0))

        # kombó-jelző: öt cella, ahány találat van egymás után, annyi kigyullad
        combo = tk.Frame(self.side, bg=cfg.PANEL)
        combo.pack(fill="x", padx=22, pady=(12, 0))
        tk.Label(combo, text="KOMBÓ", bg=cfg.PANEL, fg=cfg.MUTED,
                 font=(cfg.FONT_BOLD, 9)).pack(side="left", padx=(0, 8))
        self.combo_cells = []
        for _ in range(cfg.MAX_COMBO):
            cell = tk.Frame(combo, bg=cfg.PANEL_HI, width=30, height=8)
            cell.pack(side="left", padx=2)
            self.combo_cells.append(cell)

        # a megtalált párok és a haladássáv
        self.pairs_label = tk.Label(self.side, bg=cfg.PANEL, fg=cfg.MUTED, anchor="w",
                                    font=(cfg.FONT_BOLD, 9))
        self.pairs_label.pack(fill="x", padx=22, pady=(12, 3))
        track = tk.Frame(self.side, bg=cfg.PANEL_HI, height=6)
        track.pack(fill="x", padx=20)
        self.progress_bar = tk.Frame(track, bg=cfg.SUCCESS)
        self.progress_bar.place(x=0, y=0, relheight=1.0, relwidth=0.0)

        # nehézség- és témaválasztó, a nehézség részletei, segítség
        options = tk.Frame(self.side, bg=cfg.PANEL)
        options.pack(fill="x", padx=20)
        self.level_buttons = self.make_choice(options, "Nehézség", cfg.DIFFICULTIES,
                                              self.change_difficulty)
        self.diff_label = tk.Label(options, bg=cfg.PANEL, fg=cfg.MUTED, anchor="w",
                                   justify="left", wraplength=290, font=(cfg.FONT_FAMILY, 9))
        self.diff_label.pack(fill="x", pady=(4, 0))
        self.theme_buttons = self.make_choice(options, "Téma", cfg.THEMES, self.change_theme)
        self.hint_button = styled_button(self.side, "", self.use_hint, pady=7)
        self.hint_button.pack(fill="x", padx=20, pady=(10, 0))

        # a kártyák helye a játéktér közepén
        self.board_frame = tk.Frame(self.area, bg=cfg.BG)
        self.board_frame.place(relx=0.5, rely=0.55, anchor="center")
        self.area.bind("<Configure>", self.on_resize)

        self.make_buttons("Esc: menü  ·  Szóköz: új játék  ·  H: segítség  ·  M: hang  ·  "
                          "F11: teljes képernyő")

    def new_game(self):
        """Új pályát csinál, nullázza a számlálókat, és kiosztja a kártyákat."""
        self.cancel_all()
        self.hide_overlay()
        self.reset_effects()
        if self.daily:                                   # a napi kihívás mindig ugyanaz a nehézség
            self.difficulty = "Közepes"
            self.theme = "Jelek"
        rows, cols = cfg.DIFFICULTIES[self.difficulty]
        if self.daily:
            # a mai dátumból "magot" készítünk, így minden játékosnak ugyanaz a pálya lesz
            state = random.getstate()
            random.seed("mnemo-" + self.today())
            self.board = Board(rows, cols, cfg.THEMES[self.theme])
            random.setstate(state)
        else:
            self.board = Board(rows, cols, cfg.THEMES[self.theme])
        self.first_index = None
        self.moves = 0
        self.seconds = 0
        self.streak = 0
        self.best_streak = 0
        self.mismatches = 0
        self.hints_left = cfg.DIFFICULTY_INFO[self.difficulty]["hints"]
        self.hints_used = 0
        self.score = 0
        self.shown_score = 0
        self.counting = False
        self.timer_running = False
        self.hover = None
        self.title_label.config(text="Napi kihívás" if self.daily else "Kártyapár-kereső")
        for name, button in self.level_buttons.items():
            set_button_state(button, name == self.difficulty)
        for name, button in self.theme_buttons.items():
            set_button_state(button, name == self.theme)
        self.diff_label.config(text=self.diff_text())
        self.draw_board()
        self.update_labels()
        self.update_best_label()
        self.update_combo()

    def today(self):
        """A mai dátum ÉÉÉÉ-HH-NN alakban."""
        return date.today().isoformat()

    def diff_text(self):
        """A kiválasztott nehézség részletei: ebből látszik, mennyire nehéz."""
        info = cfg.DIFFICULTY_INFO[self.difficulty]
        pairs = self.board.pair_count()
        return (f"{info['label']} · {pairs} pár · előnézet {info['preview'] / 1000:.1f} mp · "
                f"{info['hints']} segítség\n3 csillag: legfeljebb {int(pairs * 1.5)} lépés")

    # ------------------------------------------------------------ a pálya kirajzolása
    def draw_board(self):
        """Létrehozza a kártyagombokat rácsban, és egymás után "kiosztja" őket."""
        for widget in self.board_frame.winfo_children():
            widget.destroy()
        self.buttons = []
        for index in range(len(self.board.cards)):
            row, col = divmod(index, self.board.cols)
            button = self.make_tile(self.board_frame, 100,
                                    lambda i=index: self.on_card_click(i), row, col)
            button.bind("<Enter>", lambda event, i=index: self.on_hover(i))
            button.bind("<Leave>", lambda event: self.on_hover(None))
            button.place_configure(relwidth=0.05, relheight=0.05)    # kezdetben kicsi
            self.buttons.append(button)
            self.update_card_button(index)
        self.on_resize(None)

        # kiosztás animáció, utána jön az előnézet
        self.dealing = True
        self.locked = True
        for index in range(len(self.buttons)):
            self.later(index * cfg.DEAL_STAGGER, self.deal_animation, index)
        total = len(self.buttons) * cfg.DEAL_STAGGER + 8 * 18 + 150
        self.later(total, self.show_preview)

    def deal_animation(self, index, step=0):
        """Egy kártya "beúszása": kicsiből nő a teljes méretig."""
        if index >= len(self.buttons):
            return
        grow = max(ease_out(min(step / 7, 1.0)), 0.05)
        self.buttons[index].place_configure(relwidth=grow, relheight=grow)
        if step < 7:
            self.later(18, self.deal_animation, index, step + 1)

    def show_preview(self):
        """Pár másodpercre felfordítja az összes kártyát, hogy meg lehessen jegyezni őket."""
        self.dealing = False
        self.show_banner("Jegyezd meg a kártyákat!", cfg.GOLD)
        for index, card in enumerate(self.board.cards):
            card.flip()
            self.update_card_button(index)
        self.play_tone(520, 140)
        self.later(cfg.DIFFICULTY_INFO[self.difficulty]["preview"], self.end_preview)

    def end_preview(self):
        """Lefordítja a kártyákat, és kezdődhet a játék."""
        for index, card in enumerate(self.board.cards):
            card.hide()
            self.flip_animation(index)
        self.locked = False
        self.pop_text("Találd meg a párokat!", cfg.ACCENT_HI)
        self.play_melody([(440, 90), (660, 160)])

    def on_resize(self, event):
        """Ha változik az ablak mérete, a kártyák is követik (négyzetek maradnak)."""
        if self.board is not None and self.buttons:
            self.fit_tiles(self.buttons, self.board.rows, self.board.cols,
                           cfg.SYMBOL_FONT, 0.36)

    def update_card_button(self, index):
        """A kártya állapota szerint beállítja a gomb színét és szövegét."""
        button = self.buttons[index]
        card = self.board.get_card(index)
        if card.is_face_up:
            # felfordítva: a szimbólum a saját színével (a megtalált pár zöld hátterű)
            color = cfg.SYMBOL_COLORS[cfg.THEMES[self.theme].index(card.value)]
            if card.is_matched:
                back, border = cfg.CARD_MATCHED, cfg.SUCCESS
            else:
                back, border = cfg.CARD_FACE, cfg.ACCENT_HI
            text = card.value
        else:
            # lefordítva (ha fölötte az egér, világosabb)
            hovered = (index == self.hover)
            back = cfg.CARD_BACK_HI if hovered else cfg.CARD_BACK
            border = cfg.ACCENT if hovered else cfg.CARD_BORDER
            color = cfg.CARD_PATTERN
            text = "◆"
        button.config(text=text, fg=color, bg=back, activeforeground=color,
                      activebackground=back, highlightbackground=border, highlightcolor=border)

    def on_hover(self, index):
        """Az egér fölé érésekor kiemeli a lefordított kártyát."""
        if self.dealing:
            return
        old = self.hover
        self.hover = index
        for i in (old, index):
            if i is not None and i < len(self.buttons):
                if not self.board.get_card(i).is_face_up:
                    self.update_card_button(i)

    # ------------------------------------------------------------ animációk
    def flip_animation(self, index, step=0):
        """Fordítás: a kártya összeszűkül, a közepén átvált, majd kinyílik."""
        if index >= len(self.buttons):
            return
        scale = max(abs(1 - step / 4), 0.05)            # a szélesség: 1 -> 0 -> 1
        self.buttons[index].place_configure(relwidth=scale, relheight=1.0)
        if step == 4:
            self.update_card_button(index)              # a közepén mutatjuk a másik oldalát
        if step < 8:
            self.later(20, self.flip_animation, index, step + 1)

    def pop_animation(self, index, step=0):
        """A megtalált pár "megpattan": összehúzódik, majd visszaugrik."""
        sizes = [0.88, 0.8, 0.9, 1.0]
        if index < len(self.buttons) and step < len(sizes):
            self.buttons[index].place_configure(relwidth=sizes[step], relheight=sizes[step])
            self.later(40, self.pop_animation, index, step + 1)

    def shake_animation(self, index, step=0):
        """A rossz páros kártyái megrázkódnak."""
        offsets = [-7, 7, -5, 5, -3, 3, 0]
        if index < len(self.buttons) and step < len(offsets):
            self.buttons[index].place_configure(x=offsets[step])
            self.later(28, self.shake_animation, index, step + 1)

    # ------------------------------------------------------------ játékmenet
    def on_card_click(self, index):
        """Egy kártyára kattintottak."""
        card = self.board.get_card(index)
        if self.locked or card.is_face_up:
            return

        if not self.timer_running:                      # az első kattintásra indul az óra
            self.timer_running = True
            self.later(1000, self.tick)

        card.flip()
        self.flip_animation(index)
        self.play_tone(700, 50, "click")

        if self.first_index is None:
            self.first_index = index                    # ez az első kártya
        else:
            self.moves += 1                             # a másodikkal egy lépés kész
            self.update_labels()
            self.check_pair(self.first_index, index)

    def check_pair(self, first, second):
        """Megnézi, hogy a két felfordított kártya egyezik-e."""
        self.first_index = None
        card_a = self.board.get_card(first)
        card_b = self.board.get_card(second)

        if card_a.matches(card_b):
            card_a.set_matched()
            card_b.set_matched()
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            points = cfg.MATCH_POINTS * min(self.streak, cfg.MAX_COMBO)   # a kombó szorozza
            self.change_score(points)
            self.update_combo()
            if self.streak >= 2:
                self.pop_text(f"KOMBÓ ×{self.streak}    +{points}", cfg.GOLD)
            else:
                self.pop_text(f"Találat!    +{points}", cfg.SUCCESS)
            high = min(self.streak, 6) * 90             # a kombóval egyre magasabb a hang
            self.play_melody([(560 + high, 110), (840 + high, 260)])
            for index in (first, second):
                self.later(200, self.update_card_button, index)
                self.later(210, self.pop_animation, index)
            self.update_labels()
            if self.board.is_finished():
                self.locked = True
                self.later(900, self.finish_game)
        else:
            self.streak = 0
            self.mismatches += 1
            self.change_score(-cfg.MISMATCH_PENALTY)
            self.update_combo()
            self.pop_text("Nem egyezik", cfg.MUTED)
            self.locked = True                          # amíg látszik a rossz páros, nem lehet kattintani
            for index in (first, second):
                self.later(220, self.shake_animation, index)
            self.later(cfg.MISMATCH_DELAY, self.hide_mismatch, first, second)

    def hide_mismatch(self, first, second):
        """Visszafordítja a nem egyező kártyákat, és feloldja a zárolást."""
        self.play_tone(196, 170, "thud")
        for index in (first, second):
            self.board.get_card(index).hide()
            self.flip_animation(index)
        self.locked = False

    def use_hint(self):
        """Segítség: egy másodpercre megmutat egy párt (2 lépés és pontlevonás jár érte)."""
        if self.locked or self.first_index is not None or self.hints_left == 0:
            return
        places = {}                                     # szimbólum -> hol van a két kártya
        for index, card in enumerate(self.board.cards):
            if not card.is_matched:
                places.setdefault(card.value, []).append(index)
        first, second = random.choice(list(places.values()))
        self.hints_left -= 1
        self.hints_used += 1
        self.moves += 2
        self.change_score(-cfg.HINT_PENALTY)
        self.locked = True
        self.pop_text("Segítség!    -" + str(cfg.HINT_PENALTY), cfg.ACCENT_HI)
        self.play_melody([(880, 80), (1175, 80), (1568, 200)])
        for index in (first, second):
            self.board.get_card(index).flip()
            self.flip_animation(index)
        self.later(1200, self.end_hint, first, second)
        self.update_labels()

    def end_hint(self, first, second):
        """A segítség után visszafordítja a két kártyát."""
        for index in (first, second):
            self.board.get_card(index).hide()
            self.flip_animation(index)
        self.locked = False

    def tick(self):
        """Másodpercenként növeli az időt, amíg megy az óra."""
        if self.timer_running:
            self.seconds += 1
            self.update_labels()
            self.later(1000, self.tick)

    # ------------------------------------------------------------ feliratok és pontszám
    def change_score(self, amount):
        """Módosítja a pontszámot (nem mehet nulla alá), és elindítja a felszámolást."""
        self.score = max(0, self.score + amount)
        if not self.counting:
            self.counting = True
            self.count_score()

    def count_score(self):
        """A kijelzőn fokozatosan a valódi pontszám felé számol."""
        diff = self.score - self.shown_score
        if diff == 0:
            self.counting = False
            return
        step = max(1, abs(diff) // 5)
        self.shown_score += step if diff > 0 else -step
        self.score_label.config(text=f"Pontszám   {self.shown_score:,}".replace(",", " "))
        self.later(30, self.count_score)

    def update_combo(self):
        """A kombó-jelző celláit a találatok számához igazítja."""
        for number, cell in enumerate(self.combo_cells):
            cell.config(bg=cfg.GOLD if number < self.streak else cfg.PANEL_HI)

    def update_labels(self):
        """Kiírja a lépéseket, az időt, a megtalált párokat és a segítségek számát."""
        found = 0
        for card in self.board.cards:
            if card.is_matched:
                found += 1
        pairs = self.board.pair_count()
        self.score_label.config(text=f"Pontszám   {self.shown_score:,}".replace(",", " "))
        self.moves_label.config(text=f"Lépés  {self.moves}")
        self.time_label.config(text=f"Idő  {format_time(self.seconds)}")
        self.pairs_label.config(text=f"PÁROK   {found // 2} / {pairs}")
        self.hint_button.config(text=f"Segítség ({self.hints_left})   ·   H")
        self.progress_bar.place_configure(relwidth=(found // 2) / pairs)
        # ha már a rekordnál több lépésnél tartunk, a lépésszámláló pirosra vált
        best = None if self.daily else self.score_manager.get_best(self.category())
        too_many = best is not None and self.moves > best.get("moves", 9999)
        self.moves_label.config(fg=cfg.DANGER if too_many else cfg.TEXT)

    # ------------------------------------------------------------ vége a játéknak
    def finish_game(self):
        """Vége: pontszám, csillagok, mentés, tapasztalat, eredmények, eredménypanel."""
        self.timer_running = False
        pairs = self.board.pair_count()
        old_best = None if self.daily else self.score_manager.get_best(self.category())

        # bónuszpontok
        par_seconds = pairs * cfg.PAR_SECONDS_PER_PAIR
        time_bonus = max(0, par_seconds - self.seconds) * cfg.TIME_BONUS_PER_SEC
        bonus = time_bonus
        if self.mismatches == 0:
            bonus += cfg.PERFECT_BONUS
        if self.hints_used == 0:
            bonus += cfg.NO_HINT_BONUS
        total = self.score + bonus

        # csillagok: minél kevesebb a lépés, annál több
        if self.moves <= pairs * 1.5:
            stars = 3
        elif self.moves <= pairs * 2.2:
            stars = 2
        else:
            stars = 1

        # mentés
        manager = self.score_manager
        manager.add_stat("games")
        manager.add_stat("memory_games")
        manager.add_stat("pairs", pairs)
        streak = 0
        if self.daily:
            streak = manager.finish_daily(self.today(), self.moves, self.seconds, total)
            record = False
            points_record = manager.add_points("memory_daily", total)
        else:
            record = manager.add_memory_score(self.difficulty, self.moves, self.seconds)
            points_record = manager.add_points(self.category(), total)

        # tapasztalati pont
        xp = (20 + stars * 15 + total // 40) * cfg.DIFFICULTY_INFO[self.difficulty]["xp"]
        if self.daily:
            xp *= cfg.DAILY_XP_MULT
        xp = int(xp)
        if record or points_record:
            xp += cfg.XP_RECORD_BONUS
        self.give_xp(xp)

        # eredmények (achievementek)
        profile = manager.get_profile()
        earned = ["first_win"]
        if self.mismatches == 0:
            earned.append("perfect")
        if self.best_streak >= 5:
            earned.append("combo5")
        if self.difficulty == "Könnyű" and self.seconds <= 30:
            earned.append("lightning")
        if self.difficulty == "Nehéz":
            earned.append("hard_clear")
            if self.hints_used == 0:
                earned.append("no_hint_hard")
        if stars == 3:
            earned.append("three_stars")
        if self.daily:
            earned.append("daily_first")
            if streak >= 3:
                earned.append("streak3")
        if profile["games"] >= 25:
            earned.append("marathon")
        if profile["pairs"] >= 200:
            earned.append("collector")
        for key in earned:
            self.give_achievement(key)

        # eredménypanel
        lines = ["0 pont",
                 f"{self.moves} lépés  ·  {format_time(self.seconds)}  ·  {cfg.MEMORY_RANKS[stars]}",
                 f"Hibák: {self.mismatches}  ·  leghosszabb kombó: ×{self.best_streak}",
                 f"Bónusz: +{bonus} pont  ·  +{xp} xp"]
        if self.daily:
            lines.append(f"Napi sorozat: {streak} nap")
        elif not record and old_best is not None:
            lines.append(f"A rekordod {old_best['moves']} lépés – döntsd meg!")
        elif stars == 3 and self.difficulty != "Nehéz":
            lines.append("3 csillag! Próbáld ki a következő nehézséget!")
        if record:
            highlight = "Új rekord!"
        elif points_record:
            highlight = "Új pontrekord!"
        elif self.daily:
            highlight = "Napi kihívás teljesítve!"
        else:
            highlight = ""
        title = "Napi kihívás kész!" if self.daily else "Gratulálunk!"
        labels = self.show_overlay(title, lines, highlight, "★" * stars + "☆" * (3 - stars))
        self.count_up(labels[0], total, "{:,} pont")
        self.play_melody([(523, 130), (659, 130), (784, 130), (1047, 450)])
        self.update_best_label()
        self.update_profile()

    def stop(self):
        """Leállítja az órát és az időzítőket."""
        self.timer_running = False
        super().stop()

    # ------------------------------------------------------------ kis segédek
    def category(self):
        """A ranglista kategóriája az aktuális nehézséghez."""
        return "memory_" + self.difficulty

    def change_difficulty(self, name):
        """Nehézség váltása (új játék indul; a napi kihívásból kilépünk)."""
        self.difficulty = name
        self.daily = False
        self.new_game()

    def change_theme(self, name):
        """Téma váltása (új játék indul; a napi kihívásból kilépünk)."""
        self.theme = name
        self.daily = False
        self.new_game()

    def update_best_label(self):
        """Kiírja a rekordot (vagy a mai napi eredményt)."""
        if self.daily:
            result = self.score_manager.daily_result(self.today())
            if result:
                text = f"Mai eredmény: {result['moves']} lépés · {format_time(result['seconds'])}"
            else:
                text = "Mai eredmény: még nincs"
        else:
            best = self.score_manager.get_best(self.category())
            if best:
                text = f"Rekord: {best['moves']} lépés · {format_time(best['seconds'])}"
            else:
                text = "Rekord: –"
        self.best_label.config(text=text)
