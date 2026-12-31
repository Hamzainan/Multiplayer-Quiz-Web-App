"""Flask entry point. Run init-db and seed before the first game."""
import secrets
import sqlite3
import time
from pathlib import Path
from threading import RLock

import click
from flask import Flask, Response, abort, jsonify, redirect, render_template, request, session, url_for

import questions
from analytics import results_csv
from rooms import create_room, join_room


def create_app(database=None):
    app = Flask(__name__)
    path = Path(database) if database else Path(app.instance_path) / "quiz.db"

    @app.cli.command("init-db")
    def init_db():
        questions.initialize(path)
        click.echo("Question bank ready.")

    @app.get("/health")
    def health():
        if not path.is_file():
            return jsonify(status="unavailable"), 503
        try:
            count = questions.count(path)
        except sqlite3.Error:
            return jsonify(status="unavailable"), 503
        return jsonify(status="ok", questions=count)

    app.secret_key = secrets.token_hex(32)
    app.config.update(SESSION_COOKIE_SAMESITE="Lax", MAX_CONTENT_LENGTH=65536)
    # Keep rooms local to this Flask process. Only the question bank survives a restart.
    rooms = {}
    lock = RLock()

    @app.before_request
    def identify():
        # Use a random session identity instead of asking players for personal details.
        session.setdefault("uid", secrets.token_hex(16))
        # Reject forms that do not carry the token from this browser session.
        if request.method == "POST" and request.form.get("token") != session["uid"]:
            abort(403)

    def teacher():
        # The teacher uses this computer. Remote devices can only play.
        return request.remote_addr in ("127.0.0.1", "::1")

    def guard():
        if not teacher():
            abort(403)

    @app.errorhandler(ValueError)
    def invalid(error):
        return render_template("main.html", page="error", message=str(error)), 400

    @app.get("/")
    def home():
        return render_template("main.html", page="home", teacher=teacher())

    @app.cli.command("seed")
    def seed():
        questions.seed(path)

    @app.get("/studio")
    def studio():
        guard()
        return render_template("main.html", page="studio", questions=questions.bank(path))

    @app.post("/save")
    def save():
        guard()
        form = request.form
        qid = form.get("id", type=int)
        if "delete" in form:
            questions.delete(path, qid)
        else:
            options = [form[key] for key in "abcd"]
            questions.save(path, qid, form["prompt"], options, form.get("correct", type=int))
        return redirect("/studio")

    @app.post("/create")
    def create():
        guard()
        ids = request.form.getlist("q", type=int)
        # Take a snapshot so later edits to the bank cannot change an active quiz.
        selected = [q for q in questions.bank(path) if q["id"] in ids]
        seconds = request.form.get("seconds", type=int)
        with lock:
            code = create_room(rooms, session["uid"], selected, "teams" in request.form, seconds)
        return redirect("/room/"+code)

    @app.post("/join")
    def join():
        code = request.form["code"].strip()
        name = request.form["name"].strip()
        # Tabs share the session cookie. The player URL keeps their aliases separate.
        with lock:
            join_room(rooms, code, (session["uid"], name.casefold()), name)
        return redirect(url_for("play", code=code, alias=name))

    def access(code, alias=None):
        room = rooms.get(code)
        if not room:
            abort(404)
        if alias is None:
            if room.owner != session["uid"] or not teacher():
                abort(403)
            return room, None
        # Knowing another browser's player URL does not grant access to that player.
        uid = (session["uid"], alias.casefold())
        if uid not in room.players:
            abort(403)
        return room, uid

    @app.route("/room/<code>", methods=["GET","POST"])
    @app.route("/room/<code>/player/<alias>", methods=["GET","POST"])
    def play(code, alias=None):
        # Serialize room updates so simultaneous requests cannot award points twice.
        with lock:
            room, uid = access(code, alias)
            host = uid is None
            # Check elapsed time on the server, independent of the player’s device clock.
            now = time.monotonic()
            if request.method == "POST":
                index = request.form.get("index", type=int)
                if host:
                    room.advance(index, now)
                else:
                    room.answer(uid, index, request.form.get("choice", type=int), now)
                return redirect(request.path)
            phase = room.phase(now)
            return render_template("main.html", page="room", room=room, host=host,
                                   code=code, phase=phase, uid=uid, left=max(0,room.deadline-now))

    @app.get("/room/<code>/results.csv")
    def export(code):
        room, _ = access(code)
        # Only the owner can export the completed game.
        if room.phase(time.monotonic()) != "finished":
            abort(403)
        return Response(results_csv(room), mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=results.csv"})

    return app
