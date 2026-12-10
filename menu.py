"""menu.py - a MainMenu osztály: a főmenü."""
import tkinter as tk

import settings
from base_game import make_button
from memory_game import MemoryGame
from simon_game import SimonGame


class MainMenu:
    def __init__(self, root, score_manager):
        self.root = root
        self.score_manager = score_manager
        self.frame = None               # a menü kerete
        self.current_game = None        # az éppen futó játék (None, ha a menü látszik)
        self.show()

    def show(self):
        """Felépíti és megjeleníti a menüt."""
        self.frame = tk.Frame(self.root, bg=settings.BG)
        self.frame.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(self.frame, text=settings.APP_NAME, bg=settings.BG, fg=settings.TEXT,
                 font=(settings.FONT, 48, "bold")).pack()
        tk.Label(self.frame, text="Memóriajátékok", bg=settings.BG, fg=settings.MUTED,
                 font=(settings.FONT, 16)).pack(pady=(0, 30))

        # a lambda azt mondja meg, melyik játékot indítsa a gomb
        make_button(self.frame, "Kártyapár-kereső",
                    lambda: self.start_game(MemoryGame)).pack(fill="x", pady=6)
        make_button(self.frame, "Színsorozat",
                    lambda: self.start_game(SimonGame)).pack(fill="x", pady=6)
        make_button(self.frame, "Kilépés", self.quit).pack(fill="x", pady=6)

    def start_game(self, game_class):
        """Elrejti a menüt, létrehozza és elindítja a kiválasztott játékot."""
        self.frame.destroy()
        self.current_game = game_class(self.root, self.score_manager, self.return_to_menu)
        self.current_game.start()

    def return_to_menu(self):
        """A játék után újra megjeleníti a menüt."""
        self.current_game = None
        self.show()

    def quit(self):
        """Bezárja a programot."""
        self.root.destroy()
