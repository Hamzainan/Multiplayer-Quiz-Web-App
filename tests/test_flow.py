"""Use separate Flask clients for the host and players so their cookies stay independent."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from app import create_app


class Flow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "test.db"
        self.app = create_app(self.path)
        self.app.testing = True
        for cmd in ["init-db", "seed"]:
            result = self.app.test_cli_runner().invoke(args=[cmd])
            self.assertEqual(result.exit_code, 0, result.exception)
        self.host, self.a, self.b = [self.app.test_client() for _ in range(3)]
        for client in [self.host, self.a, self.b]:
            client.get("/")
        self.assertIn(b"Question bank", self.host.get("/studio").data)

    def post(self, client, url, status=302, **fields):
        with client.session_transaction() as session:
            fields["token"] = session["uid"]
        response = client.post(url, data=fields)
        self.assertEqual(response.status_code, status, response.data[:300])
        return response.location

    def start(self, **options):
        url = self.post(self.host, "/create", q=[1], seconds=20, **options)
        code = url.split("/")[-1]
        self.sky = self.post(self.a, "/join", name="Sky", code=code)
        self.post(self.b, "/join", 400, name="sky", code=code)
        self.mint = self.post(self.b, "/join", name="Mint", code=code)
        self.assertIn(b"Start game", self.host.get(url).data)
        self.post(self.host, url, index=-1)
        return url

    def test_team_game(self):
        url = self.start(teams="on")
        self.post(self.host, "/save", id=1, delete="yes")
        self.assertIn(b"Flask", self.a.get(self.sky).data)
        self.post(self.a, self.sky, index=0, choice=1)
        self.post(self.a, self.sky, 400, index=0, choice=1)
        self.assertIn(b"100", self.b.get(self.mint).data)
        self.post(self.b, self.mint, index=0, choice=2)
        self.assertIn(b"Round closed", self.host.get(url).data)
        self.post(self.host, url, index=0)
        self.assertIn(b"Coral wins", self.host.get(url).data)
        csv = url + "/results.csv"
        self.assertIn(b"1,1,0,50.0", self.host.get(csv).data)
        self.assertEqual(self.a.get(csv).status_code, 403)

    @patch("app.time.monotonic")
    def test_timeout(self, clock):
        clock.return_value = 100
        url = self.start()
        self.post(self.a, self.sky, index=0, choice=1)
        clock.return_value = 120
        self.assertIn(b"No answer", self.b.get(self.mint).data)
        self.post(self.b, self.mint, 400, index=0, choice=1)
        self.post(self.host, url, index=0)
        self.assertIn(b"1,0,1,50.0", self.host.get(url+"/results.csv").data)

    def test_player_feedback(self):
        url = self.start()
        self.post(self.a, self.sky, index=0, choice=0)
        wrong = self.a.get(self.sky).data
        self.assertIn(b'answer wrong', wrong)
        self.assertIn(b'Incorrect', wrong)
        self.assertNotIn(b'answer right', wrong)
        self.assertNotIn(b'Incorrect', self.b.get(self.mint).data)
        self.post(self.b, self.mint, index=0, choice=1)
        self.assertIn(b'Correct! +100 points', self.b.get(self.mint).data)
        review = self.a.get(self.sky).data
        self.assertIn(b'answer right', review)
        self.assertIn(b'answer wrong', review)
        self.assertIn(b'Correct answer: <strong>B', review)
        self.assertNotIn(b'Incorrect', self.host.get(url).data)

    def test_editor(self):
        data = dict(prompt="Example", a="X", b="Y", c="Z", d="W", correct=0)
        self.post(self.host, "/save", **data)
        self.assertIn(b"Example", self.host.get("/studio").data)
        self.post(self.host, "/save", id=11, **dict(data, prompt="Updated"))
        self.assertIn(b"Updated", self.host.get("/studio").data)
        self.post(self.host, "/save", 400, **dict(data, a="Y"))
        self.post(self.host, "/save", id=11, delete="yes")
        self.assertNotIn(b"Updated", self.host.get("/studio").data)
        remote = self.a.get("/studio", environ_overrides={"REMOTE_ADDR":"192.168.1.3"})
        self.assertEqual(remote.status_code, 403)

    def test_shared_browser_tabs(self):
        host = self.post(self.host, "/create", q=[1], seconds=20, teams="on")
        code = host.split("/")[-1]
        def join(name):
            return self.post(self.host, "/join", code=code, name=name)
        sky, mint = join("Sky"), join("Mint")
        self.assertNotEqual(sky, mint)
        self.assertEqual(join("Sky"), sky)
        self.assertEqual(self.a.get(sky).status_code, 403)
        self.post(self.a, mint, 403, index=0, choice=1)
        self.post(self.host, host, index=-1)
        self.post(self.host, sky, index=0, choice=1)
        self.post(self.host, sky, 400, index=0, choice=2)
        self.post(self.host, mint, index=0, choice=2)
        self.post(self.host, host, index=0)
        csv = self.host.get(host + "/results.csv").data
        self.assertIn(b"Sky,Coral,100", csv)
        self.assertIn(b"Mint,Indigo,0", csv)

    def test_history_survives_restart_and_is_local_only(self):
        self.assertIn(b"No completed games", self.host.get("/history").data)
        url = self.start(teams="on")
        self.post(self.a, self.sky, index=0, choice=1)
        self.post(self.b, self.mint, index=0, choice=0)
        self.assertEqual(self.host.get("/history/1").status_code, 404)
        self.post(self.host, url, index=0)
        self.post(self.host, url, 400, index=0)
        self.assertEqual(self.host.get("/history/2").status_code, 404)
        expected = self.host.get(url + "/results.csv").data
        self.post(self.host, "/save", id=1, delete="yes")
        client = create_app(self.path).test_client()
        self.assertIn(b"50.0% correct", client.get("/history").data)
        detail = client.get("/history/1").data
        for text in [b"Flask", b"Sky Coral", b"Mint Indigo", b"1 wrong", b"100 pts"]:
            self.assertIn(text, detail)
        self.assertEqual(client.get("/history/1/results.csv").data, expected)
        for route in ["/history", "/history/1", "/history/1/results.csv"]:
            self.assertEqual(client.get(route, environ_overrides={"REMOTE_ADDR":"192.168.1.3"}).status_code, 403)

    def test_classic_archive_retry(self):
        import sqlite3
        url = self.start()
        self.post(self.a, self.sky, index=0, choice=1)
        self.post(self.b, self.mint, index=0, choice=1)
        with patch("app.history.save", side_effect=sqlite3.OperationalError("busy")), self.assertLogs(self.app.logger):
            self.post(self.host, url, 503, index=0)
        self.assertIn(b"Show results", self.host.get(url).data)
        self.post(self.host, url, index=0)
        data = self.host.get("/history/1").data
        self.assertIn(b"Classic", data)
        self.assertIn(b"100.0%", data)
        self.assertNotIn(b"Coral", data)
