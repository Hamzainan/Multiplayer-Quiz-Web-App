"""Use a fresh room registry in each test to avoid sharing player state."""
import unittest
from unittest.mock import patch

from rooms import create_room, join_room


class RoomTests(unittest.TestCase):
    def setUp(self):
        self.rooms = {}
        self.code = create_room(self.rooms, "host", [{}], True, 20)
        self.room = self.rooms[self.code]

    def test_join_and_alternate_teams(self):
        for name in ("Sky", "Mint", "Pine"):
            join_room(self.rooms, self.code, name, name)
        self.assertEqual([p["team"] for p in self.room.players.values()],
                         ["Coral", "Indigo", "Coral"])

    def test_invalid_or_missing_code(self):
        for code in ("", "123", "123abc", "000000"):
            with self.assertRaises(ValueError):
                join_room(self.rooms, code, "a", "Sky")
        self.assertFalse(self.room.players)

    def test_owner_and_duplicate_alias(self):
        with self.assertRaises(ValueError):
            self.room.join("host", "Teacher")
        self.room.join("a", "Sky")
        with self.assertRaises(ValueError):
            self.room.join("b", "sKY")

    def test_code_collision(self):
        rooms = {}
        with patch("rooms.secrets.randbelow", side_effect=[0, 0, 1]):
            first = create_room(rooms, "a", [{}], False, 20)
            second = create_room(rooms, "b", [{}], False, 20)
        self.assertEqual((first, second), ("100000", "100001"))
        self.assertEqual(rooms[first].owner, "a")

    def test_same_player_rejoins(self):
        self.room.join("a", "Sky")
        self.room.join("a", "Sky")

        self.assertEqual(len(self.room.players), 1)
        self.assertEqual(self.room.players["a"]["team"], "Coral")

    def test_tab_identity(self):
        from rooms import player_key
        self.assertEqual(player_key("s", " SKY "), player_key("s", "Sky"))
        self.assertNotEqual(player_key("s", "Sky"), player_key("s", "Mint"))
        self.assertNotEqual(player_key("s", "Sky"), player_key("t", "Sky"))
