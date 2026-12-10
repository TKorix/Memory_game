"""base_game.py - a BaseGame osztály: a két játék közös őse."""
import tkinter as tk
from tkinter import messagebox

import settings


def make_button(parent, text, command):
    """Egyforma kinézetű gombot csinál."""
    return tk.Button(parent, text=text, command=command, font=(settings.FONT, 12),
                     bg=settings.BUTTON, fg=settings.TEXT, activebackground=settings.ACCENT,
                     activeforeground=settings.TEXT, bd=0, padx=16, pady=6, cursor="hand2")


def make_option_menu(parent, variable, names, command):
    """Legördülő választót csinál (pl. nehézségi szint)."""
    menu = tk.OptionMenu(parent, variable, *names, command=command)
    menu.config(font=(settings.FONT, 12), bg=settings.BUTTON, fg=settings.TEXT,
                activebackground=settings.ACCENT, activeforeground=settings.TEXT,
                bd=0, highlightthickness=0, padx=10)
    menu["menu"].config(font=(settings.FONT, 12), bg=settings.BUTTON, fg=settings.TEXT)
    return menu


class BaseGame:
    """A két játék közös őse. Ami mindkettőben ugyanaz, az itt van."""

    def __init__(self, root, score_manager, on_exit):
        self.root = root                    # a főablak
        self.score_manager = score_manager  # a ranglista kezelője
        self.on_exit = on_exit              # ezt hívjuk, ha vissza kell lépni a menübe
        self.frame = tk.Frame(root, bg=settings.BG)   # a játék kerete
        self.timers = []                    # a várakozó időzítők

    def start(self):
        """A játékok felülírják: felépítik a felületet és elindítják a játékot."""
        raise NotImplementedError

    def later(self, ms, function, *arguments):
        """Ennyi ezredmásodperc múlva meghívja a függvényt."""
        self.timers.append(self.root.after(ms, function, *arguments))

    def stop(self):
        """Megszakítja az összes várakozó időzítőt."""
        for timer in self.timers:
            self.root.after_cancel(timer)
        self.timers = []

    def show_scores(self, category):
        """Felugró ablakban megmutatja a top 5 eredményt."""
        top = self.score_manager.get_top(category)
        if not top:
            text = "Még nincs eredmény."
        else:
            lines = []
            for number, entry in enumerate(top, start=1):
                if "level" in entry:
                    lines.append(f"{number}.  {entry['level']}. szint")
                else:
                    lines.append(f"{number}.  {entry['moves']} lépés, {entry['seconds']} mp")
            text = "\n".join(lines)
        messagebox.showinfo("Ranglista", text)

    def back_to_menu(self):
        """Leállítja a játékot, törli a keretét, és visszalép a főmenübe."""
        self.stop()
        self.frame.destroy()
        self.on_exit()
