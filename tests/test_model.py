import json
import os
import tempfile
import unittest

from model.dino_game import DinoGame, Obstacle, PropType
from model.enums import GameEvent, ItemId, PetMood, SkinId, StatType
from model.observer import Observer
from model.pet import Pet
from model.shop import Shop


class SpyObserver(Observer):
    def __init__(self):
        self.events = []

    def update(self, event_name, data=None):
        self.events.append((event_name, data))


class ModelTests(unittest.TestCase):

    def test_pet_mood_and_stats_use_enums(self):
        pet = Pet("Tama")
        obs = SpyObserver()
        pet.add_observer(obs)

        self.assertEqual(pet.mood, PetMood.HAPPY)
        pet.apply_effects({StatType.HAPPINESS: -70})
        self.assertEqual(pet.mood, PetMood.SAD)

        pet.apply_effects({StatType.ENERGY: -80})
        self.assertEqual(pet.mood, PetMood.SLEEPY)

        self.assertTrue(pet.start_sleep())
        self.assertEqual(pet.mood, PetMood.ASLEEP)
        self.assertTrue(any(ev == GameEvent.ACTION_SLEEP for ev, _ in obs.events))

        pet.wake_up()
        self.assertFalse(pet.is_sleeping)
        self.assertTrue(any(ev == GameEvent.ACTION_WAKE_UP for ev, _ in obs.events))

    def test_shop_buy_item_and_skin(self):
        pet = Pet("Tama")
        pet.money = 120
        shop = Shop(pet)
        obs = SpyObserver()
        pet.add_observer(obs)

        self.assertTrue(shop.buy(ItemId.JABLKO))
        self.assertEqual(pet.money, 110)
        self.assertTrue(any(ev == GameEvent.ACTION_BUY_SUCCESS and data == ItemId.JABLKO for ev, data in obs.events))

        self.assertFalse(shop.buy_skin(SkinId.KROLIK))
        self.assertTrue(any(ev == GameEvent.ACTION_SKIN_BUY_FAIL for ev, _ in obs.events))

        self.assertTrue(shop.buy_skin(SkinId.KOTEK))
        self.assertEqual(pet.active_skin, SkinId.KOTEK)
        self.assertTrue(pet.owns_skin(SkinId.KOTEK))
        self.assertTrue(any(ev == GameEvent.ACTION_SKIN_BOUGHT and data == SkinId.KOTEK for ev, data in obs.events))

    def test_dino_game_observable_and_scoring(self):
        game = DinoGame()
        obs = SpyObserver()
        game.add_observer(obs)

        game.jump()
        self.assertTrue(game.is_jumping)
        self.assertEqual(game.get_player_entity().prop_id, PropType.PLAYER_JUMP)
        self.assertTrue(any(ev == GameEvent.MINIGAME_UPDATED for ev, _ in obs.events))

        # Place obstacle just behind player so next update counts a pass
        game.obstacles.append(Obstacle(PropType.ROCK, x=2.0, y=0.0, width=3, height=1))
        game.update(0.1)
        self.assertEqual(game.score, 1)

        # Collide with obstacle at player position
        game.player_y = 0.0
        game.is_jumping = False
        game.obstacles.append(Obstacle(PropType.CACTUS_SMALL, x=game.player_x, y=0.0, width=3, height=1))
        game.update(0.01)
        self.assertTrue(game.is_game_over)
        self.assertTrue(any(ev == GameEvent.MINIGAME_GAME_OVER for ev, _ in obs.events))

    def test_save_and_load_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            save_path = os.path.join(tmpdir, "save.json")
            pet = Pet("Mruczek")
            pet.save_file = save_path
            pet.money = 150
            pet.high_score = 12
            pet.unlock_skin(SkinId.KOTEK)
            pet.save_state()

            # Verify JSON stores clean string values
            with open(save_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.assertEqual(raw["active_skin"], "kotek")

            loaded = Pet("Domyslny")
            loaded.save_file = save_path
            self.assertTrue(loaded.load_state())
            self.assertEqual(loaded.name, "Mruczek")
            self.assertEqual(loaded.money, 150)
            self.assertEqual(loaded.high_score, 12)
            self.assertIs(loaded.active_skin, SkinId.KOTEK)
            self.assertIn(SkinId.KOTEK, loaded.owned_skins)
