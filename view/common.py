from enum import StrEnum

from controller.types import ActionType, MenuAction, MenuId
from model.enums import GameEvent, PetField, PetMood, SkinId, StatType
from model.shop import SHOP_ITEMS


class MessageStyle(StrEnum):
    GOOD = "good"
    INFO = "info"
    WARN = "warn"
    BAD = "bad"
    SLEEPY = "sleepy"
    MONEY = "money"
    TEXT = "text"
    HINT = "hint"


class UiText(StrEnum):
    APP_TITLE = "Tamogatchi"
    STATS = "Statystyki"
    MENU = "Menu"
    ACTIONS = "Akcje"
    MESSAGE = "Komunikat"
    HINT = "Podpowiedź"
    MINIGAME_TITLE = "Mini-gra: Zabawa (Chrome Dino)"
    GAME_OVER = "KONIEC GRY!"
    BACK_TO_MENU = "Wróć do menu"
    SHOP = "Sklep"
    SKINS = "Skórki"
    SLEEP = "Sen"
    DEATH = "Koniec"


STATS_FIELDS = frozenset({
    PetField.HUNGER,
    PetField.ENERGY,
    PetField.HAPPINESS,
    PetField.HEALTH,
    PetField.MONEY,
    PetField.HIGH_SCORE,
})
PET_FIELDS = frozenset({
    PetField.MOOD,
    PetField.ACTIVE_SKIN,
    PetField.IS_SLEEPING,
    PetField.IS_ALIVE,
})
MENU_FIELDS = frozenset({
    PetField.MONEY,
    PetField.CAN_PLAY,
    PetField.IS_ALIVE,
    PetField.IS_SLEEPING,
})

STAT_LABELS = {
    StatType.HUNGER: "Glod",
    StatType.ENERGY: "Energia",
    StatType.HAPPINESS: "Szczescie",
    StatType.HEALTH: "Zdrowie",
}

ACTION_LABELS = {
    ActionType.SHOP: UiText.SHOP.value,
    ActionType.PLAY: "Zabawa",
    ActionType.SLEEP: "Śpij",
    ActionType.WAKE: "Obudź",
    ActionType.EXIT: "Wyjście",
    ActionType.BACK: "Wróć",
    ActionType.RESURRECT: "Odródź",
    ActionType.SKINS: UiText.SKINS.value,
}

MENU_TITLES = {
    MenuId.MAIN: UiText.MENU.value,
    MenuId.SHOP: UiText.SHOP.value,
    MenuId.SKINS: UiText.SKINS.value,
    MenuId.SLEEP: UiText.SLEEP.value,
    MenuId.DEATH: UiText.DEATH.value,
}

SKIN_NAMES = {
    SkinId.CLASSIC: "Klasyczny",
    SkinId.KOTEK: "Kotek",
    SkinId.KROLIK: "Krolik",
    SkinId.ROBOT: "Robot",
}

MOOD_CAPTIONS = {
    PetMood.HAPPY: "Szczesliwy",
    PetMood.SAD: "Smutny",
    PetMood.SLEEPY: "Spiacy",
    PetMood.ASLEEP: "Spi... +1 energii / 2 s",
    PetMood.DEAD: "Nie zyje",
}

WELCOME = ("Witaj w Tamagotchi! Zadbaj o swojego zwierzaka.", MessageStyle.INFO)
DIED_WHILE_AWAY = ("Pod twoja nieobecnosc zwierzak umarl (X_X). Wybierz 'Odrodz'!", MessageStyle.BAD)


def skin_name(skin_id):
    return SKIN_NAMES.get(skin_id, str(skin_id))


def _item_name(item_id, shop=None):
    items = shop.items if shop is not None else SHOP_ITEMS
    item = items.get(item_id)
    return item.name if item else str(item_id)


def action_label(action: MenuAction, pet, shop):
    if action.kind == ActionType.BUY_ITEM and action.target is not None:
        item = shop.items[action.target]
        return f"{item.name}({item.price}$)"
    if action.kind == ActionType.SELECT_SKIN and action.target is not None:
        skin_id = action.target
        if skin_id == pet.active_skin:
            return f"{skin_name(skin_id)}*"
        if pet.owns_skin(skin_id):
            return skin_name(skin_id)
        return f"{skin_name(skin_id)}({shop.skin_prices[skin_id]}$)"
    return ACTION_LABELS.get(action.kind, str(action.kind.value))


def is_action_available(action: MenuAction, pet, shop):
    if action.kind == ActionType.PLAY:
        return pet.can_play()
    if action.kind == ActionType.BUY_ITEM and action.target is not None:
        return shop.can_afford(action.target)
    if action.kind == ActionType.SELECT_SKIN and action.target is not None:
        return shop.can_afford_skin(action.target)
    return True


def _with_missing_money(text, price, pet):
    missing = price - pet.money
    if missing > 0:
        return f"{text}  [brakuje {missing}$]", MessageStyle.WARN
    return text, MessageStyle.INFO


def describe_action(action: MenuAction, pet, shop):
    if action.kind == ActionType.PLAY and pet.is_alive and not pet.can_play():
        return (
            f"Za malo energii (min. {pet.MIN_ENERGY_TO_PLAY}%). "
            "Wybierz 'Spij' albo kup kawe.",
            MessageStyle.WARN,
        )

    if action.kind == ActionType.BUY_ITEM and action.target is not None:
        item = shop.items[action.target]
        sep = "," if len(item.effects) > 2 else ", "
        effects = sep.join(
            f"{STAT_LABELS.get(stat, str(stat))} {amount:+g}"
            for stat, amount in item.effects.items()
        )
        text = f"{item.name} ({item.price}$): {effects or 'nic nie zmienia'}"
        return _with_missing_money(text, item.price, pet)

    if action.kind == ActionType.SELECT_SKIN and action.target is not None:
        skin_id = action.target
        name = skin_name(skin_id)
        if skin_id == pet.active_skin:
            return f"Skorka {name} - zwierzak ma ja na sobie", MessageStyle.INFO
        if pet.owns_skin(skin_id):
            return f"Skorka {name} - kupiona, Enter zaklada", MessageStyle.INFO
        price = shop.skin_prices[skin_id]
        return _with_missing_money(f"Skorka {name} ({price}$): Enter = kup i zaloz", price, pet)

    return None


def _play_message(data):
    if not isinstance(data, dict):
        return "Super zabawa!", MessageStyle.GOOD
    score = data.get("score", 0)
    money = data.get("money", 0)
    if data.get("is_new_record") and score > 0:
        return f"NOWY REKORD ({score} pkt)! Zdobyto +{money}$!", MessageStyle.GOOD
    if score > 0:
        return f"Super bieg! Przeskoczono {score} przeszkod (+{money}$).", MessageStyle.GOOD
    return "Koniec biegu! Nastepnym razem pojdzie lepiej.", MessageStyle.WARN


def _skins_word(n):
    if n == 1:
        return "1 skorke"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} skorki"
    return f"{n} skorek"


def _died_message(data):
    lost_money = data.get("lost_money", 0) if isinstance(data, dict) else 0
    lost_skins = len(data.get("lost_skins", [])) if isinstance(data, dict) else 0
    lost_record = data.get("lost_high_score", 0) if isinstance(data, dict) else 0
    lost = []
    if lost_money:
        lost.append(f"{lost_money}$")
    if lost_skins:
        lost.append(_skins_word(lost_skins))
    if lost_record:
        lost.append("rekord")
    if not lost:
        return "Zwierzak umarl (X_X). Wybierz 'Odrodz', by go wskrzesic!", MessageStyle.BAD
    joined = lost[0] if len(lost) == 1 else ", ".join(lost[:-1]) + " i " + lost[-1]
    return f"Zwierzak umarl (X_X). Stracono {joined}.", MessageStyle.BAD


def message_for(event_name, data=None, shop=None):
    handlers = {
        GameEvent.PET_DIED: _died_message,
        GameEvent.PET_RESURRECTED: lambda d: ("Magia! Zwierzak dostal drugie zycie!", MessageStyle.GOOD),
        GameEvent.PET_RENAMED: lambda d: (f"Zwierzak ma teraz na imie: {d}!", MessageStyle.GOOD),
        GameEvent.ACTION_PLAY: _play_message,
        GameEvent.ACTION_PLAY_REFUSED: lambda d: (
            "Zwierzak jest zbyt zmeczony na zabawe. Niech sie przespi!",
            MessageStyle.WARN,
        ),
        GameEvent.ACTION_FEED: lambda d: ("Mniam! (+Glod)", MessageStyle.GOOD),
        GameEvent.ACTION_SLEEP: lambda d: ("Zwierzak zasnal. Zzz... (+1 energii co 2 s)", MessageStyle.SLEEPY),
        GameEvent.ACTION_SLEEP_REFUSED: lambda d: ("Zwierzak jest wypoczety - nie chce spac.", MessageStyle.INFO),
        GameEvent.ACTION_WAKE_UP: lambda d: (
            ("Zwierzak sie wyspal! Energia 100%.", MessageStyle.GOOD)
            if isinstance(d, dict) and d.get("rested")
            else ("Pobudka! Zwierzak wstal przed czasem.", MessageStyle.INFO)
        ),
        GameEvent.ACTION_BUY_SUCCESS: lambda d: (f"Kupiono i uzyto: {_item_name(d, shop)}!", MessageStyle.GOOD),
        GameEvent.ACTION_BUY_FAIL: lambda d: (
            f"Za malo kasy na: {_item_name(d, shop)}! Baw sie, by zarobic.",
            MessageStyle.BAD,
        ),
        GameEvent.ACTION_SKIN_BOUGHT: lambda d: (
            f"Kupiono skorke: {skin_name(d)}! Zwierzak juz ja nosi.",
            MessageStyle.GOOD,
        ),
        GameEvent.ACTION_SKIN_BUY_FAIL: lambda d: (f"Za malo kasy na skorke: {skin_name(d)}!", MessageStyle.BAD),
        GameEvent.ACTION_SKIN_EQUIPPED: lambda d: (f"Zalozono skorke: {skin_name(d)}.", MessageStyle.INFO),
    }
    make = handlers.get(event_name)
    return make(data) if make else None
