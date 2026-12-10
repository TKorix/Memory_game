"""simon_game.py - a SimonGame osztály: a színsorozat-játék."""
import random
import tkinter as tk
from tkinter import messagebox

import settings
from base_game import BaseGame, make_button, make_option_menu


class SimonGame(BaseGame):
    """A program felvillant egy színsorozatot, a játékosnak vissza kell játszania.

    Minden helyes kör után a sorozat eggyel hosszabb lesz. Az első hibáig tart.
    """

    def __init__(self, root, score_manager, on_exit):
        super().__init__(root, score_manager, on_exit)
        self.speed = "Normál"           # a kiválasztott sebesség
        self.sequence = []              # a megjegyzendő színek (0-3) sorrendben
        self.player_pos = 0             # a játékos hányadiknál tart
        self.level = 0                  # az aktuális kör (= a sorozat hossza)
        self.accepting_input = False    # nyomhat-e most a játékos
        self.buttons = []               # a négy színes gomb
        self.level_label = None         # a szintet kiíró felirat
        self.status_label = None        # az üzenet ("Figyelj!", "Te jössz!")
        self.speed_var = None

    def start(self):
        """Felépíti a felületet, és elindítja az első játékot."""
        self.frame.place(relx=0.5, rely=0.5, anchor="center")
        self.build_ui()
        self.new_game()

    def build_ui(self):
        """Létrehozza a feliratokat, a sebességválasztót és a négy színes gombot."""
        tk.Label(self.frame, text="Színsorozat", bg=settings.BG, fg=settings.TEXT,
                 font=(settings.FONT, 24, "bold")).pack(pady=(0, 12))

        # sebességválasztó
        top = tk.Frame(self.frame, bg=settings.BG)
        top.pack()
        tk.Label(top, text="Sebesség:", bg=settings.BG, fg=settings.MUTED,
                 font=(settings.FONT, 12)).pack(side="left", padx=8)
        self.speed_var = tk.StringVar(value=self.speed)
        make_option_menu(top, self.speed_var, settings.SIMON_SPEEDS,
                         self.change_speed).pack(side="left")

        # szint és üzenet
        self.level_label = tk.Label(self.frame, bg=settings.BG, fg=settings.TEXT,
                                    font=(settings.FONT, 14))
        self.level_label.pack(pady=(12, 0))
        self.status_label = tk.Label(self.frame, bg=settings.BG, fg=settings.ACCENT,
                                     font=(settings.FONT, 18, "bold"))
        self.status_label.pack(pady=4)

        # a négy színes gomb 2x2-es rácsban
        pad = tk.Frame(self.frame, bg=settings.BG)
        pad.pack(pady=10)
        self.buttons = []
        for index in range(4):
            normal = settings.SIMON_COLORS[index][0]
            button = tk.Button(pad, width=14, height=6, bd=0, cursor="hand2", bg=normal,
                               activebackground=normal,
                               command=lambda i=index: self.on_color_click(i))
            button.grid(row=index // 2, column=index % 2, padx=6, pady=6)
            self.buttons.append(button)

        # gombok
        bottom = tk.Frame(self.frame, bg=settings.BG)
        bottom.pack(pady=14)
        make_button(bottom, "Új játék", self.new_game).pack(side="left", padx=6)
        make_button(bottom, "Ranglista", self.open_scores).pack(side="left", padx=6)
        make_button(bottom, "Vissza a menübe", self.back_to_menu).pack(side="left", padx=6)

    def new_game(self):
        """Kiüríti a sorozatot, nullázza a szintet, és elindítja az első kört."""
        self.stop()
        self.sequence = []
        self.player_pos = 0
        self.level = 0
        for index in range(4):
            self.set_color(index, False)
        self.level_label.config(text="Szint: 0")
        self.status_label.config(text="Készülj!")
        self.later(700, self.next_round)

    def next_round(self):
        """Új véletlen színt tesz a sorozat végére, és lejátssza az egészet."""
        self.sequence.append(random.randrange(4))
        self.level += 1
        self.player_pos = 0
        self.level_label.config(text="Szint: " + str(self.level))
        self.play_sequence()

    def play_sequence(self):
        """Letiltja a bevitelt, egymás után felvillantja a színeket, a végén engedélyezi a bevitelt."""
        self.accepting_input = False
        self.status_label.config(text="Figyelj!")
        wait = 500
        for color in self.sequence:
            self.later(wait, self.flash, color)
            wait += settings.SIMON_SPEEDS[self.speed] + settings.SIMON_GAP
        self.later(wait, self.enable_input)

    def enable_input(self):
        """A lejátszás után a játékos jön."""
        self.accepting_input = True
        self.status_label.config(text="Te jössz!")

    def flash(self, index):
        """Rövid időre felvillantja a gombot (világosabb szín), majd visszaállítja."""
        self.set_color(index, True)
        self.later(settings.SIMON_SPEEDS[self.speed], self.set_color, index, False)

    def set_color(self, index, lit):
        """Beállítja a gomb színét (lit=True: világít)."""
        normal, bright = settings.SIMON_COLORS[index]
        color = bright if lit else normal
        self.buttons[index].config(bg=color, activebackground=color)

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
        if self.player_pos == len(self.sequence):   # az egész sorozatot eltalálta
            self.accepting_input = False
            self.status_label.config(text="Helyes!")
            self.later(1000, self.next_round)

    def game_over(self):
        """Hiba: elmenti az elért szintet, és üzenetet mutat."""
        self.accepting_input = False
        completed = self.level - 1                  # ennyi kört teljesített
        self.status_label.config(text="Hibás szín!")
        record = self.score_manager.add_simon_score(self.speed, completed)
        text = f"Elért szint: {completed}"
        if record:
            text += "\nÚj rekord!"
        self.root.update()
        messagebox.showinfo("Játék vége", text)

    def stop(self):
        """Megszakítja a folyamatban lévő időzítéseket (after_cancel)."""
        self.accepting_input = False
        super().stop()

    def change_speed(self, name):
        """Sebesség váltása (új játék indul)."""
        self.speed = name
        self.new_game()

    def open_scores(self):
        """Megmutatja az aktuális sebesség ranglistáját."""
        self.show_scores("simon_" + self.speed)
