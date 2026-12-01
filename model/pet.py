import json
import os
from datetime import datetime
from model.enums import GameEvent, PetField, PetMood, SkinId, StatType
from model.observer import Observable
from model.skins import DEFAULT_SKIN, SKIN_PRICES


class Pet(Observable):
    HUNGER_DROP_PER_SEC = 1 / 5
    ENERGY_DROP_PER_SEC = 0.8 / 5
    HAPPINESS_DROP_PER_SEC = 1.2 / 5
    HEALTH_DROP_PER_SEC = 1.0
    LOW_STAT_THRESHOLD = 20
    SLEEPY_THRESHOLD = 30
    SAD_THRESHOLD = 40
    MIN_ENERGY_TO_PLAY = SLEEPY_THRESHOLD
    SLEEP_ENERGY_PER_SEC = 1 / 2
    MONEY_PER_OBSTACLE = 10
    MAX_NAME_LENGTH = 20

    def __init__(self, name="Tama"):
        super().__init__()
        self.name = name
        self.is_alive = True
        self.is_sleeping = False
        self.money = 0
        self.high_score = 0

        self.owned_skins = {DEFAULT_SKIN}
        self.active_skin = DEFAULT_SKIN

        self.hunger = 100
        self.energy = 100
        self.happiness = 100
        self.health = 100

        self.last_update = datetime.now()
        self.save_file = "save.json"
        self._last_notified = self._snapshot()

    def _snapshot(self):
        return {
            PetField.NAME: self.name,
            PetField.IS_ALIVE: self.is_alive,
            PetField.IS_SLEEPING: self.is_sleeping,
            PetField.MONEY: self.money,
            PetField.HIGH_SCORE: self.high_score,
            PetField.ACTIVE_SKIN: self.active_skin,
            PetField.OWNED_SKINS: frozenset(self.owned_skins),
            PetField.HUNGER: self.hunger,
            PetField.ENERGY: self.energy,
            PetField.HAPPINESS: self.happiness,
            PetField.HEALTH: self.health,
            PetField.MOOD: self.mood,
            PetField.CAN_PLAY: self.can_play(),
        }

    def _collect_stats_diff(self):
        current = self._snapshot()
        prev = self._last_notified
        fields = {k for k, v in current.items() if prev.get(k) != v}
        numeric = {PetField.HUNGER, PetField.ENERGY, PetField.HAPPINESS, PetField.HEALTH}
        rounded = {
            k for k in fields
            if (round(current[k]) != round(prev.get(k, 0)) if k in numeric else True)
        }
        self._last_notified = current
        return {"fields": fields, "rounded": rounded}

    def _notify_stats_changed(self, force=False):
        diff = self._collect_stats_diff()
        if diff["fields"] or force:
            self.notify_observers(GameEvent.STATS_CHANGED, diff)

    def _clamp(self, value):
        return max(0.0, min(100.0, float(value)))

    def _apply_stat_changes(self, changes, force_notify=False):
        if not self.is_alive:
            return
        for stat_name, amount in changes.items():
            current_val = getattr(self, stat_name)
            setattr(self, stat_name, self._clamp(current_val + amount))

        if self.health == 0:
            self._die()

        self._notify_stats_changed(force=force_notify)

    def _die(self):
        lost_money = self.money
        lost_skins = sorted(self.owned_skins - {DEFAULT_SKIN})
        lost_high_score = self.high_score
        self._lose_belongings()
        self.health = 0.0
        self.is_alive = False
        self.is_sleeping = False
        self.notify_observers(
            GameEvent.PET_DIED,
            {
                "lost_money": lost_money,
                "lost_skins": lost_skins,
                "lost_high_score": lost_high_score,
            },
        )

    def _lose_belongings(self):
        self.money = 0
        self.high_score = 0
        self.owned_skins = {DEFAULT_SKIN}
        self.active_skin = DEFAULT_SKIN

    def _update_stat(self, stat_name, amount):
        self._apply_stat_changes({stat_name: amount}, force_notify=True)

    def feed(self):
        if not self.is_alive:
            return
        self._apply_stat_changes({StatType.HUNGER: 30, StatType.ENERGY: 5}, force_notify=True)
        self.notify_observers(GameEvent.ACTION_FEED)

    def start_sleep(self):
        if not self.is_alive or self.is_sleeping:
            return False
        if self.energy >= 100:
            self.notify_observers(GameEvent.ACTION_SLEEP_REFUSED)
            return False
        self.is_sleeping = True
        self.notify_observers(GameEvent.ACTION_SLEEP)
        return True

    def wake_up(self):
        if not self.is_sleeping:
            return False
        self._wake(rested=False)
        return True

    def _wake(self, rested):
        self.is_sleeping = False
        self.notify_observers(GameEvent.ACTION_WAKE_UP, {"rested": rested})

    def play(self, score=0):
        if not self.is_alive:
            return
        return self.record_minigame_result(score)

    def can_play(self):
        return self.is_alive and not self.is_sleeping and self.energy >= self.MIN_ENERGY_TO_PLAY

    def start_play(self):
        if not self.is_alive:
            return False
        if not self.can_play():
            self.notify_observers(GameEvent.ACTION_PLAY_REFUSED, self.MIN_ENERGY_TO_PLAY)
            return False
        return True

    def record_minigame_result(self, score: int = 0):
        if not self.is_alive:
            return 0

        money_earned = max(0, score) * self.MONEY_PER_OBSTACLE
        self.money += money_earned

        is_new_record = score > self.high_score
        if is_new_record:
            self.high_score = score

        self._apply_stat_changes(
            {StatType.HAPPINESS: 25, StatType.ENERGY: -15, StatType.HUNGER: -15},
            force_notify=True,
        )

        self.notify_observers(
            GameEvent.ACTION_PLAY,
            {
                "score": score,
                "money": money_earned,
                "high_score": self.high_score,
                "is_new_record": is_new_record,
            },
        )
        return money_earned

    def resurrect(self):
        self.is_alive = True
        self.is_sleeping = False
        self.hunger = 100
        self.energy = 100
        self.happiness = 100
        self.health = 100
        self.last_update = datetime.now()
        self.notify_observers(GameEvent.PET_RESURRECTED)
        self._notify_stats_changed(force=True)

    def rename(self, name):
        cleaned = " ".join(str(name).split())[:self.MAX_NAME_LENGTH]
        if not cleaned:
            return False
        self.name = cleaned
        self.notify_observers(GameEvent.PET_RENAMED, self.name)
        return True

    def spend(self, amount):
        if amount < 0 or self.money < amount:
            return False
        self.money -= amount
        return True

    def apply_effects(self, effects):
        self._apply_stat_changes(effects, force_notify=True)

    @property
    def mood(self) -> PetMood:
        if not self.is_alive:
            return PetMood.DEAD
        if self.is_sleeping:
            return PetMood.ASLEEP
        if self.energy < self.SLEEPY_THRESHOLD:
            return PetMood.SLEEPY
        if self.happiness < self.SAD_THRESHOLD:
            return PetMood.SAD
        return PetMood.HAPPY

    def owns_skin(self, skin_id):
        return skin_id in self.owned_skins

    def unlock_skin(self, skin_id):
        if skin_id not in SKIN_PRICES:
            return False
        self.owned_skins.add(SkinId(skin_id))
        self.active_skin = SkinId(skin_id)
        return True

    def equip_skin(self, skin_id):
        if not self.is_alive or not self.owns_skin(skin_id):
            return False
        skin = SkinId(skin_id)
        self.active_skin = skin
        self.notify_observers(GameEvent.ACTION_SKIN_EQUIPPED, skin)
        return True

    def _seconds_until_low(self, value, drop_per_sec):
        return max(0.0, (value - self.LOW_STAT_THRESHOLD) / drop_per_sec)

    def pass_time(self, seconds):
        if not self.is_alive or seconds <= 0:
            return

        if self.is_sleeping:
            until_rested = (100 - self.energy) / self.SLEEP_ENERGY_PER_SEC
            asleep = min(seconds, until_rested)
            self._advance(asleep, self.SLEEP_ENERGY_PER_SEC)
            seconds -= asleep
            if self.is_alive and self.energy >= 100:
                self._wake(rested=True)

        if self.is_alive and seconds > 0:
            self._advance(seconds, -self.ENERGY_DROP_PER_SEC)

        self.last_update = datetime.now()
        self._notify_stats_changed(force=False)

    def _advance(self, seconds, energy_per_sec):
        hungry_from = self._seconds_until_low(self.hunger, self.HUNGER_DROP_PER_SEC)
        if energy_per_sec < 0:
            tired_from = self._seconds_until_low(self.energy, -energy_per_sec)
            harm = [(min(hungry_from, tired_from), seconds)]
        else:
            tired_until = min(seconds, max(0.0, (self.LOW_STAT_THRESHOLD - self.energy) / energy_per_sec))
            harm = [(0.0, tired_until), (max(tired_until, hungry_from), seconds)]

        health_left = self.health / self.HEALTH_DROP_PER_SEC
        damage_seconds, died_at = 0.0, None
        for start, end in harm:
            length = max(0.0, end - start)
            if damage_seconds + length >= health_left and died_at is None and length > 0:
                died_at = start + (health_left - damage_seconds)
            damage_seconds += length
        if died_at is not None:
            seconds, damage_seconds = died_at, health_left

        self.hunger = self._clamp(self.hunger - seconds * self.HUNGER_DROP_PER_SEC)
        self.energy = self._clamp(self.energy + seconds * energy_per_sec)
        self.happiness = self._clamp(self.happiness - seconds * self.HAPPINESS_DROP_PER_SEC)

        if damage_seconds > 0:
            self.health = self._clamp(self.health - damage_seconds * self.HEALTH_DROP_PER_SEC)
            if died_at is not None or self.health == 0:
                self._die()

    def save_state(self):
        data = {
            "name": self.name,
            "is_alive": self.is_alive,
            "is_sleeping": self.is_sleeping,
            "money": self.money,
            "high_score": self.high_score,
            "owned_skins": sorted(str(s) for s in self.owned_skins),
            "active_skin": str(self.active_skin),
            "hunger": self.hunger,
            "energy": self.energy,
            "happiness": self.happiness,
            "health": self.health,
            "last_update": self.last_update.isoformat(),
        }
        tmp_file = self.save_file + ".tmp"
        with open(tmp_file, "w") as f:
            json.dump(data, f)
        os.replace(tmp_file, self.save_file)

    def load_state(self):
        if not os.path.exists(self.save_file):
            return False

        try:
            with open(self.save_file, "r") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                raise ValueError("zapis nie jest obiektem JSON")
            state = {
                "name": str(data.get("name", self.name)),
                "is_alive": bool(data.get("is_alive", True)),
                "is_sleeping": bool(data.get("is_sleeping", False)),
                "money": int(data.get("money", 0)),
                "high_score": int(data.get("high_score", 0)),
                "hunger": self._clamp(data.get("hunger", 100)),
                "energy": self._clamp(data.get("energy", 100)),
                "happiness": self._clamp(data.get("happiness", 100)),
                "health": self._clamp(data.get("health", 100)),
                "owned_skins": list(data.get("owned_skins", [])),
                "active_skin": data.get("active_skin", DEFAULT_SKIN),
            }
            last_update = data.get("last_update")
            saved_time = datetime.fromisoformat(last_update) if last_update else datetime.now()
        except (OSError, ValueError, TypeError):
            self._set_aside_bad_save()
            return False

        self.name = state["name"]
        self.is_alive = state["is_alive"] and state["health"] > 0
        self.is_sleeping = state["is_sleeping"] and self.is_alive
        self.money = max(0, state["money"])
        self.high_score = max(0, state["high_score"])
        self.hunger = state["hunger"]
        self.energy = state["energy"]
        self.happiness = state["happiness"]
        self.health = state["health"]

        owned = set()
        for s in state["owned_skins"]:
            try:
                skin = SkinId(s)
            except ValueError:
                continue
            if skin in SKIN_PRICES:
                owned.add(skin)
        self.owned_skins = owned | {DEFAULT_SKIN}

        try:
            active = SkinId(state["active_skin"])
        except ValueError:
            active = DEFAULT_SKIN
        self.active_skin = active if active in self.owned_skins else DEFAULT_SKIN

        if not self.is_alive:
            self._lose_belongings()

        if self.is_alive:
            time_diff = (datetime.now() - saved_time).total_seconds()
            if time_diff > 0:
                self.pass_time(time_diff)
        self._last_notified = self._snapshot()
        return True

    def _set_aside_bad_save(self):
        try:
            os.replace(self.save_file, self.save_file + ".bad")
        except OSError:
            pass
