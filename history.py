"""SQLite snapshots of finished games, independent of the editable question bank."""
import json
import sqlite3
from contextlib import closing


def initialize(path):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS game_history (
            id INTEGER PRIMARY KEY,
            code TEXT NOT NULL,
            finished TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            mode TEXT NOT NULL,
            players INTEGER NOT NULL,
            success REAL NOT NULL,
            report TEXT NOT NULL
        )""")


def save(path, code, report):
    # Room codes may be reused after a restart. Each result has its own ID.
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""INSERT INTO game_history(code,mode,players,success,report)
                      VALUES (?,?,?,?,?)""",
                   (code, report["mode"], len(report["players"]), report["success"],
                    json.dumps(report, ensure_ascii=False)))


def recent(path, page=1):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        # Read one extra row to determine whether to show the next page.
        rows = db.execute("""SELECT id,code,finished,mode,players,success FROM game_history
                             ORDER BY id DESC LIMIT 11 OFFSET ?""", ((page-1)*10,)).fetchall()
        return rows[:10], len(rows) > 10


def get(path, game_id):
    with closing(sqlite3.connect(path)) as db:
        row = db.execute("SELECT code,finished,report FROM game_history WHERE id=?",
                         (game_id,)).fetchone()
        if row:
            return dict(code=row[0], finished=row[1], **json.loads(row[2]))
