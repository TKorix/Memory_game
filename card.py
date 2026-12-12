"""card.py - a Card osztály: egyetlen kártya a kártyapár-keresőben."""


class Card:
    """Egy kártya: tudja, melyik szimbólumot rejti, és milyen állapotban van."""

    def __init__(self, value):
        self.value = value          # a kártya szimbóluma
        self.is_face_up = False     # fel van-e fordítva
        self.is_matched = False     # megtalálták-e már a párját

    def flip(self):
        """Megfordítja a kártyát."""
        self.is_face_up = not self.is_face_up

    def hide(self):
        """Lefordítja a kártyát."""
        self.is_face_up = False

    def set_matched(self):
        """Megtalált párnak jelöli, és felfordítva hagyja."""
        self.is_matched = True
        self.is_face_up = True

    def matches(self, other):
        """Igaz, ha a két kártya értéke megegyezik."""
        return self.value == other.value
