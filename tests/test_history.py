import tempfile
import unittest
from pathlib import Path
import history


class Archive(unittest.TestCase):
    def test_reused_code_and_pagination(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "quiz.db"
            history.initialize(path)
            for i in range(11):
                history.save(path, "123456", dict(mode="Classic", players=["Ada"], success=i))
            history.initialize(path)
            rows, more = history.recent(path)
            self.assertTrue(more)
            self.assertEqual([r["success"] for r in rows], list(range(10, 0, -1)))
            self.assertEqual(history.recent(path, 2)[0][0]["success"], 0)
            self.assertEqual(history.get(path, 1)["success"], 0)
            self.assertIsNone(history.get(path, 99))
