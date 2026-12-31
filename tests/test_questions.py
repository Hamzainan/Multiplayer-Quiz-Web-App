"""Use a temporary database so tests never alter the classroom question bank."""
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from app import create_app


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "quiz.db"
        app = create_app(self.path)
        self.client = app.test_client()
        self.runner = app.test_cli_runner()

    def initialize(self):
        result = self.runner.invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.exception)

    def test_missing_database(self):
        self.assertEqual(self.client.get("/health").status_code, 503)

    def test_reinitialize_preserves_questions_and_hides_key(self):
        self.initialize()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO questions VALUES (1,'2 + 2?','1','2','3','4',3)")
        self.initialize()
        self.assertEqual(self.client.get("/health").json, {"status": "ok", "questions": 1})

    def test_invalid_key(self):
        self.initialize()
        with closing(sqlite3.connect(self.path)) as db:
            with self.assertRaises(sqlite3.IntegrityError):
                db.execute("INSERT INTO questions VALUES (1,'2 + 2?','1','2','3','4',4)")

    def test_length_limits(self):
        import questions
        self.initialize()
        choices = ["A" * 90, "B", "C", "D"]
        questions.save(self.path, None, "Q" * 180, choices, 0)
        with self.assertRaises(ValueError):
            questions.save(self.path, None, "Q" * 181, choices, 0)
        choices[0] += "A"
        with self.assertRaises(ValueError):
            questions.save(self.path, None, "Next", choices, 0)
        self.assertEqual(questions.count(self.path), 1)
