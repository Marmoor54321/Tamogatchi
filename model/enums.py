from enum import StrEnum


class StatType(StrEnum):
    HUNGER = "hunger"
    ENERGY = "energy"
    HAPPINESS = "happiness"
    HEALTH = "health"


class PetMood(StrEnum):
    HAPPY = "happy"
    SAD = "sad"
    SLEEPY = "sleepy"
    ASLEEP = "asleep"
    DEAD = "dead"


class SkinId(StrEnum):
    CLASSIC = "classic"
    KOTEK = "kotek"
    KROLIK = "krolik"
    ROBOT = "robot"


class ItemId(StrEnum):
    JABLKO = "jablko"
    BURGER = "burger"
    KAWA = "kawa"
    LEK = "lek"
    LODY = "lody"


class PetField(StrEnum):
    NAME = "name"
    IS_ALIVE = "is_alive"
    IS_SLEEPING = "is_sleeping"
    MONEY = "money"
    HIGH_SCORE = "high_score"
    ACTIVE_SKIN = "active_skin"
    OWNED_SKINS = "owned_skins"
    HUNGER = "hunger"
    ENERGY = "energy"
    HAPPINESS = "happiness"
    HEALTH = "health"
    MOOD = "mood"
    CAN_PLAY = "can_play"


class GameEvent(StrEnum):
    STATS_CHANGED = "stats_changed"
    PET_DIED = "pet_died"
    PET_RESURRECTED = "pet_resurrected"
    PET_RENAMED = "pet_renamed"
    ACTION_FEED = "action_feed"
    ACTION_SLEEP = "action_sleep"
    ACTION_SLEEP_REFUSED = "action_sleep_refused"
    ACTION_WAKE_UP = "action_wake_up"
    ACTION_PLAY = "action_play"
    ACTION_PLAY_REFUSED = "action_play_refused"
    ACTION_BUY_SUCCESS = "action_buy_success"
    ACTION_BUY_FAIL = "action_buy_fail"
    ACTION_SKIN_BOUGHT = "action_skin_bought"
    ACTION_SKIN_BUY_FAIL = "action_skin_buy_fail"
    ACTION_SKIN_EQUIPPED = "action_skin_equipped"
    MINIGAME_UPDATED = "minigame_updated"
    MINIGAME_GAME_OVER = "minigame_game_over"
