"""main.py - a program belépési pontja. Indítás: python main.py"""
import os
import tkinter as tk

import settings
from menu import MainMenu
from scores import ScoreManager


def toggle_fullscreen(event):
    """F11: teljes képernyő ki-be."""
    root = event.widget.winfo_toplevel()
    root.attributes("-fullscreen", not root.attributes("-fullscreen"))


def main():
    root = tk.Tk()
    root.title(settings.APP_NAME)
    root.geometry(settings.WINDOW_SIZE)
    root.configure(bg=settings.BG)
    root.bind("<F11>", toggle_fullscreen)

    # a ranglista fájlja a program mellé kerül, akárhonnan indítjuk
    folder = os.path.dirname(os.path.abspath(__file__))
    score_manager = ScoreManager(os.path.join(folder, settings.SCORE_FILE))

    MainMenu(root, score_manager)
    root.mainloop()


if __name__ == "__main__":
    main()
