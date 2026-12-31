"""Regression cases for a full Classic game and independent rooms."""
import unittest
from rooms import Room
from questions import QUESTIONS


def new_room(teams=False):
    questions = [{"correct_index": q[-1], "prompt": q[0]} for q in QUESTIONS]
    return Room(questions, teams, 10)


class Rules(unittest.TestCase):
    def test_classic_all_ten(self):
        room = new_room()
        room.join("a", "Sky")
        room.join("b", "Mint")
        for i, question in enumerate(QUESTIONS):
            room.advance(i - 1, i * 20)
            for uid in ("a", "b"):
                room.answer(uid, i, question[-1], i * 20 + 1)
            self.assertEqual(room.phase(i * 20 + 2), "review")
        room.advance(9, 200)
        self.assertEqual(room.phase(200), "finished")
        self.assertEqual([p["score"] for p in room.standings()], [1000, 1000])
        self.assertEqual(room.averages(), {})
        self.assertEqual([r[-1] for r in room.statistics()], [100.0] * 10)

    def test_independent_rooms_and_stale_submissions(self):
        first, second = new_room(), new_room()
        for room in first, second:
            room.join("a", "Sky")
        first.advance(-1, 0)
        first.answer("a", 0, 1, 1)
        first.advance(0, 2)
        with self.assertRaises(ValueError):
            first.answer("a", 0, 1, 3)
        with self.assertRaises(ValueError):
            first.join("c", "Cloud")
        self.assertEqual(second.phase(3), "lobby")
        self.assertEqual(second.players["a"]["score"], 0)

    def test_deadline_and_unknown_player(self):
        room = new_room()
        room.join("a", "Sky")
        room.advance(-1, 0)
        with self.assertRaises(ValueError):
            room.answer("b", 0, 1, 9)
        with self.assertRaises(ValueError):
            room.answer("a", 0, 1, 10)
        self.assertEqual(room.answers[0], {})

    def test_bad_inputs_and_early_advance(self):
        room = new_room()
        for name in ["", "A B", "x" * 17]:
            with self.assertRaises(ValueError):
                room.join("a", name)
        room.join("a", "Sky")
        room.advance(-1, 0)
        with self.assertRaises(ValueError):
            room.advance(0, 1)
        with self.assertRaises(ValueError):
            room.answer("a", 0, 4, 1)
        self.assertEqual(room.phase(10), "review")

    def test_finish_hook_only_once_and_retry(self):
        from unittest.mock import Mock
        save = Mock(side_effect=[OSError(), None])
        room = Room([{"correct_index": 0}], False, 10)
        room.join("a", "Sky")
        room.advance(-1, 0, save)
        save.assert_not_called()
        with self.assertRaises(OSError):
            room.advance(0, 10, save)
        self.assertEqual(room.phase(10), "review")
        room.advance(0, 11, save)
        with self.assertRaises(ValueError):
            room.advance(0, 12, save)
        self.assertEqual(save.call_count, 2)
