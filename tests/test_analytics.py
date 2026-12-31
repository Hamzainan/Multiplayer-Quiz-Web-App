"""Check that displayed scores and exported rows describe the same game."""
import csv
import io
import unittest

from analytics import results_csv
from rooms import Room


class AnalyticsTests(unittest.TestCase):
    def test_team_mean(self):
        room = Room([{"correct_index": 1}], True, 10)
        room.join("a", "Sky")
        with self.assertRaises(ValueError):
            room.advance(-1, 0)
        room.join("b", "Mint")
        room.join("c", "River")
        room.advance(-1, 0)
        room.answer("a", 0, 1, 1)
        room.answer("b", 0, 1, 2)
        room.answer("c", 0, 0, 3)
        self.assertEqual(room.averages(), {"Coral": 50, "Indigo": 100})

    def setUp(self):
        self.room = Room([{"prompt": 'İzmir, "A"?', "correct_index": 0}], False, 10)
        self.room.join("a", "Mint")
        self.room.join("b", "Sky")
        self.room.advance(-1, 0)
        self.room.answer("b", 0, 0, 1)
        self.room.advance(0, 10)

    def test_csv_roundtrip(self):
        rows = list(csv.reader(io.StringIO(results_csv(self.room))))
        self.assertEqual(rows[-1], ['Q: İzmir, "A"?', "1", "0", "1", "50.0"])

    def test_rank_by_score(self):
        self.assertEqual([p["name"] for p in self.room.standings()], ["Sky", "Mint"])

    def test_blank_is_in_denominator(self):
        self.assertEqual(self.room.statistics()[0][1:], [1, 0, 1, 50.0])

    def test_report_includes_blanks_and_no_session_ids(self):
        from analytics import report
        data = report(self.room)
        self.assertEqual(data["success"], 50)
        self.assertEqual(data["questions"][0][1:4], [1, 0, 1])
        self.assertEqual(set(data["players"][0]), {"name", "team", "score"})
        self.assertEqual(data["teams"], {})
