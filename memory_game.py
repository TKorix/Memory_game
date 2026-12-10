"""memory_game.py - a MemoryGame osztály: a kártyapár-kereső játék."""
import tkinter as tk
from tkinter import messagebox

import settings
from base_game import BaseGame, make_button, make_option_menu
from board import Board


class MemoryGame(BaseGame):
    """Két kártyát fordítunk fel: ha egyeznek, felfordítva maradnak."""

    def __init__(self, root, score_manager, on_exit):
        super().__init__(root, score_manager, on_exit)
        self.difficulty = "Közepes"     # a kiválasztott nehézségi szint
        self.board = None               # a pálya (Board)
        self.buttons = []               # a kártyák (egy gomb = egy kártya)
        self.first_index = None         # az első felfordított kártya sorszáma
        self.locked = False             # igaz, amíg nem lehet kattintani
        self.moves = 0                  # lépések száma
        self.seconds = 0                # eltelt idő
        self.timer_running = False      # megy-e az óra
        self.moves_label = None         # a lépéseket kiíró felirat
        self.time_label = None          # az időt kiíró felirat
        self.level_var = None
        self.board_frame = None

    def start(self):
        """Felépíti a felületet, és elindítja az első játékot."""
        self.frame.place(relx=0.5, rely=0.5, anchor="center")
        self.build_ui()
        self.new_game()

    def build_ui(self):
        """Létrehozza a feliratokat, a gombokat és a kártyák helyét."""
        tk.Label(self.frame, text="Kártyapár-kereső", bg=settings.BG, fg=settings.TEXT,
                 font=(settings.FONT, 24, "bold")).pack(pady=(0, 12))

        # nehézségválasztó
        top = tk.Frame(self.frame, bg=settings.BG)
        top.pack()
        tk.Label(top, text="Nehézség:", bg=settings.BG, fg=settings.MUTED,
                 font=(settings.FONT, 12)).pack(side="left", padx=8)
        self.level_var = tk.StringVar(value=self.difficulty)
        make_option_menu(top, self.level_var, settings.DIFFICULTIES,
                         self.change_difficulty).pack(side="left")

        # lépések és idő
        info = tk.Frame(self.frame, bg=settings.BG)
        info.pack(pady=12)
        self.moves_label = tk.Label(info, bg=settings.BG, fg=settings.TEXT,
                                    font=(settings.FONT, 14))
        self.moves_label.pack(side="left", padx=20)
        self.time_label = tk.Label(info, bg=settings.BG, fg=settings.TEXT,
                                   font=(settings.FONT, 14))
        self.time_label.pack(side="left", padx=20)

        # a kártyák helye
        self.board_frame = tk.Frame(self.frame, bg=settings.BG)
        self.board_frame.pack(pady=8)

        # gombok
        bottom = tk.Frame(self.frame, bg=settings.BG)
        bottom.pack(pady=14)
        make_button(bottom, "Új játék", self.new_game).pack(side="left", padx=6)
        make_button(bottom, "Ranglista", self.open_scores).pack(side="left", padx=6)
        make_button(bottom, "Vissza a menübe", self.back_to_menu).pack(side="left", padx=6)

    def new_game(self):
        """Új pályát csinál, és nullázza a számlálókat."""
        self.stop()
        rows, cols = settings.DIFFICULTIES[self.difficulty]
        self.board = Board(rows, cols, settings.SYMBOLS)
        self.first_index = None
        self.locked = False
        self.moves = 0
        self.seconds = 0
        self.draw_board()
        self.update_labels()

    def draw_board(self):
        """Létrehozza a kártyagombokat rácsban."""
        for widget in self.board_frame.winfo_children():
            widget.destroy()
        self.buttons = []
        for index in range(len(self.board.cards)):
            # a lambda megjegyzi, hogy melyik kártyához tartozik a gomb
            button = tk.Button(self.board_frame, width=4, height=2, bd=0, cursor="hand2",
                               font=(settings.SYMBOL_FONT, 24, "bold"),
                               command=lambda i=index: self.on_card_click(i))
            button.grid(row=index // self.board.cols, column=index % self.board.cols,
                        padx=4, pady=4)
            self.buttons.append(button)
            self.update_card_button(index)

    def update_card_button(self, index):
        """A kártya állapota szerint beállítja a gomb szövegét és színét."""
        card = self.board.get_card(index)
        if card.is_matched:
            text, color = card.value, settings.GREEN
        elif card.is_face_up:
            text, color = card.value, settings.CARD_FACE
        else:
            text, color = "?", settings.CARD_BACK
        text_color = settings.CARD_TEXT if card.is_face_up else settings.MUTED
        self.buttons[index].config(text=text, bg=color, fg=text_color,
                                   activebackground=color, activeforeground=text_color)

    def on_card_click(self, index):
        """Egy kártyára kattintottak."""
        card = self.board.get_card(index)
        if self.locked or card.is_face_up:
            return                              # most nem lehet kattintani

        if not self.timer_running:              # az első kattintásra indul az óra
            self.timer_running = True
            self.later(1000, self.tick)

        card.flip()
        self.update_card_button(index)

        if self.first_index is None:
            self.first_index = index            # ez az első kártya
        else:
            self.moves += 1                     # a másodikkal egy lépés kész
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
            self.update_card_button(first)
            self.update_card_button(second)
            if self.board.is_finished():
                self.finish_game()
        else:
            self.locked = True                  # amíg látszik a rossz páros, nem lehet kattintani
            self.later(settings.MISMATCH_DELAY, self.hide_mismatch, first, second)

    def hide_mismatch(self, first, second):
        """Visszafordítja a nem egyező kártyákat."""
        self.board.get_card(first).hide()
        self.board.get_card(second).hide()
        self.update_card_button(first)
        self.update_card_button(second)
        self.locked = False

    def tick(self):
        """Másodpercenként növeli az időt, amíg megy az óra."""
        if self.timer_running:
            self.seconds += 1
            self.update_labels()
            self.later(1000, self.tick)

    def update_labels(self):
        """Kiírja a lépéseket és az időt."""
        self.moves_label.config(text="Lépés: " + str(self.moves))
        self.time_label.config(text="Idő: " + str(self.seconds) + " mp")

    def finish_game(self):
        """Vége a játéknak: elmenti az eredményt, és üzenetet mutat."""
        self.timer_running = False
        record = self.score_manager.add_memory_score(self.difficulty, self.moves, self.seconds)
        text = f"{self.moves} lépés, {self.seconds} másodperc."
        if record:
            text += "\nÚj rekord!"
        self.root.update()                      # előbb kirajzolja az utolsó párt
        messagebox.showinfo("Gratulálunk!", text)

    def stop(self):
        """Leállítja az órát és az időzítőket."""
        self.timer_running = False
        super().stop()

    def change_difficulty(self, name):
        """Nehézségi szint váltása (új játék indul)."""
        self.difficulty = name
        self.new_game()

    def open_scores(self):
        """Megmutatja az aktuális nehézség ranglistáját."""
        self.show_scores("memory_" + self.difficulty)
