"""scores.py - a ScoreManager osztály: a ranglista mentése és betöltése (JSON fájl)."""
import json

import settings


def memory_key(entry):
    """Kártyajátéknál a kevesebb lépés a jobb, döntetlennél a kevesebb idő."""
    return (entry["moves"], entry["seconds"])


def simon_key(entry):
    """Simonnál a magasabb szint a jobb (mínusz, mert a rendezés növekvő)."""
    return -entry["level"]


class ScoreManager:
    def __init__(self, filename):
        self.filename = filename
        self.scores = {}            # kategória -> eredmények listája
        self.load()

    def load(self):
        """Betölti a fájlt. Ha nincs meg vagy hibás, üres ranglistával indulunk."""
        try:
            with open(self.filename, "r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError):
            data = {}
        if isinstance(data, dict):
            self.scores = data
        else:
            self.scores = {}

    def save(self):
        """Kiírja a ranglistát a fájlba."""
        try:
            with open(self.filename, "w", encoding="utf-8") as file:
                json.dump(self.scores, file, indent=2)
        except OSError:
            pass                    # ha nem sikerül menteni, a játék fut tovább

    def add_memory_score(self, difficulty, moves, seconds):
        """Kártyajáték eredmény mentése. Igaz, ha új rekord."""
        entry = {"moves": moves, "seconds": seconds}
        return self._add_score("memory_" + difficulty, entry, memory_key)

    def add_simon_score(self, speed, level):
        """Simon eredmény mentése. Igaz, ha új rekord. A 0 szintet nem mentjük."""
        if level < 1:
            return False
        entry = {"level": level}
        return self._add_score("simon_" + speed, entry, simon_key)

    def _add_score(self, category, entry, sort_key):
        """Beteszi az eredményt, rendezi, csak az első 5-öt tartja meg, és ment."""
        results = self.scores.setdefault(category, [])
        results.append(entry)
        results.sort(key=sort_key)
        del results[settings.MAX_SCORES:]
        self.save()
        return results[0] is entry      # az első lett-e az új eredmény?

    def get_top(self, category):
        """Az adott kategória legjobb eredményei."""
        return self.scores.get(category, [])

    def get_best(self, category):
        """A legjobb eredmény, vagy None, ha még nincs."""
        top = self.get_top(category)
        if top:
            return top[0]
        return None
