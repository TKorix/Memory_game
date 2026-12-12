"""scores.py - a ScoreManager osztály: ranglista, profil és eredmények mentése (JSON fájl).

A scores szótár kulcsai:
  "memory_Könnyű", "simon_Normál" ... : a legjobb 5 eredmény
  "profile"      : egyetlen szótár a játékos adataival (tapasztalat, statisztika, napi sorozat)
  "achievements" : a megszerzett eredmények listája
  "points"       : a legjobb pontszámok kategóriánként
  "daily"        : a napi kihívások eredményei
"""
import json
from datetime import date, timedelta

import settings as cfg


def memory_key(entry):
    """Kártyajátéknál a kevesebb lépés a jobb, döntetlennél a kevesebb idő."""
    return (entry.get("moves", 9999), entry.get("seconds", 9999))


def simon_key(entry):
    """Simonnál a magasabb szint a jobb (mínusz, mert a rendezés növekvő)."""
    return -entry.get("level", 0)


class ScoreManager:
    """Betölti, rendezi és elmenti az eredményeket és a játékos profilját."""

    def __init__(self, filename):
        self.filename = filename
        self.scores = {}            # kategória -> lista (lásd a fájl tetején)
        self.load()

    # ------------------------------------------------------------ fájlkezelés
    def load(self):
        """Betölti a fájlt. Ha nincs meg vagy hibás, üres ranglistával indulunk."""
        self.scores = {}
        try:
            with open(self.filename, "r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError):
            return
        if isinstance(data, dict):
            for category, results in data.items():
                if isinstance(results, list):
                    self.scores[category] = [r for r in results if isinstance(r, dict)]

    def save(self):
        """Kiírja az adatokat a fájlba."""
        try:
            with open(self.filename, "w", encoding="utf-8") as file:
                json.dump(self.scores, file, ensure_ascii=False, indent=2)
        except OSError:
            pass                    # ha nem sikerül menteni, a játék fut tovább

    # ------------------------------------------------------------ ranglista
    def add_memory_score(self, difficulty, moves, seconds):
        """Kártyajáték eredmény: kevesebb lépés a jobb, döntetlennél a kevesebb idő."""
        entry = {"moves": moves, "seconds": seconds, "date": self._today()}
        return self._add_score("memory_" + difficulty, entry, memory_key)

    def add_simon_score(self, speed, level):
        """Simon eredmény: a magasabb szint a jobb. A 0 szintet nem mentjük."""
        if level < 1:
            return False
        entry = {"level": level, "date": self._today()}
        return self._add_score("simon_" + speed, entry, simon_key)

    def _add_score(self, category, entry, sort_key):
        """Beteszi az eredményt, rendezi, csak az első 5-öt tartja meg, és ment.

        Igaz, ha az új eredmény lett az első (új rekord).
        """
        results = self.scores.setdefault(category, [])
        results.append(entry)
        results.sort(key=sort_key)
        del results[cfg.MAX_SCORES:]
        self.save()
        return results[0] is entry

    def get_top(self, category):
        """Az adott kategória legjobb eredményei."""
        return self.scores.get(category, [])[:cfg.MAX_SCORES]

    def get_best(self, category):
        """Az adott kategória legjobb eredménye, vagy None, ha még nincs."""
        top = self.get_top(category)
        if top:
            return top[0]
        return None

    # ------------------------------------------------------------ pontszámok
    def points_table(self):
        """A legjobb pontszámokat tartalmazó szótár (ha még nincs, létrehozza)."""
        table = self.scores.setdefault("points", [])
        if not table:
            table.append({})
        return table[0]

    def get_points(self, category):
        """A kategória legjobb pontszáma (0, ha még nincs)."""
        return self.points_table().get(category, 0)

    def add_points(self, category, points):
        """Elmenti a pontszámot, ha jobb a régi rekordnál. Igaz, ha új pontrekord."""
        table = self.points_table()
        if points > table.get(category, 0):
            table[category] = points
            self.save()
            return True
        return False

    # ------------------------------------------------------------ profil és szintek
    def get_profile(self):
        """A játékos profilja (szótár). Ha még nincs, létrehozza."""
        data = self.scores.setdefault("profile", [])
        if not data:
            data.append({})
        profile = data[0]
        for key in ("xp", "games", "memory_games", "simon_games", "pairs", "rounds",
                    "streak", "best_streak"):
            profile.setdefault(key, 0)
        profile.setdefault("last_daily", "")
        return profile

    @staticmethod
    def level_for(xp):
        """A tapasztalati pontokhoz tartozó játékos-szint."""
        return int((xp / cfg.XP_BASE) ** 0.5) + 1

    @staticmethod
    def xp_for(level):
        """Ennyi tapasztalati pont kell az adott szint eléréséhez."""
        return cfg.XP_BASE * (level - 1) ** 2

    def add_xp(self, amount):
        """Hozzáad tapasztalati pontot. Visszaadja a régi és az új szintet."""
        profile = self.get_profile()
        old_level = self.level_for(profile["xp"])
        profile["xp"] += int(amount)
        self.save()
        return old_level, self.level_for(profile["xp"])

    def level_progress(self):
        """(szint, a szinten belül megszerzett xp, a következő szinthez kellő xp)."""
        xp = self.get_profile()["xp"]
        level = self.level_for(xp)
        start = self.xp_for(level)
        return level, xp - start, self.xp_for(level + 1) - start

    def add_stat(self, name, amount=1):
        """Egy statisztikát növel (pl. játszott játékok száma)."""
        profile = self.get_profile()
        profile[name] = profile.get(name, 0) + amount
        self.save()

    # ------------------------------------------------------------ eredmények (achievementek)
    def has_achievement(self, key):
        """Megszerezte-e már a játékos ezt az eredményt."""
        for item in self.scores.get("achievements", []):
            if item.get("id") == key:
                return True
        return False

    def unlock(self, key):
        """Megszerzi az eredményt. Igaz, ha most szerezte meg először."""
        if self.has_achievement(key):
            return False
        self.scores.setdefault("achievements", []).append({"id": key, "date": self._today()})
        self.save()
        return True

    # ------------------------------------------------------------ napi kihívás
    def daily_result(self, day):
        """A megadott nap (ÉÉÉÉ-HH-NN) eredménye, vagy None."""
        for item in self.scores.get("daily", []):
            if item.get("day") == day:
                return item
        return None

    def finish_daily(self, day, moves, seconds, score):
        """Elmenti a napi kihívás eredményét, és frissíti a napi sorozatot. Visszaadja a sorozatot."""
        results = self.scores.setdefault("daily", [])
        old = self.daily_result(day)
        if old is None:
            results.append({"day": day, "moves": moves, "seconds": seconds, "score": score})
        elif (moves, seconds) < (old.get("moves", 9999), old.get("seconds", 9999)):
            old.update({"moves": moves, "seconds": seconds, "score": score})
        del results[:-30]                              # csak az utolsó 30 napot őrizzük

        profile = self.get_profile()
        if profile["last_daily"] != day:               # a sorozat naponta egyszer nő
            yesterday = (date.fromisoformat(day) - timedelta(days=1)).isoformat()
            if profile["last_daily"] == yesterday:
                profile["streak"] += 1
            else:
                profile["streak"] = 1
            profile["last_daily"] = day
            profile["best_streak"] = max(profile["best_streak"], profile["streak"])
        self.save()
        return profile["streak"]

    def current_streak(self, today):
        """A mai napon érvényes napi sorozat (ha tegnap vagy ma játszott, él)."""
        profile = self.get_profile()
        yesterday = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
        if profile["last_daily"] in (today, yesterday):
            return profile["streak"]
        return 0

    @staticmethod
    def _today():
        return date.today().isoformat()
