"""SQLite storage and validation for the teacher editor."""
import sqlite3
from contextlib import closing

# Synthetic classroom examples. The last number is the zero-based answer.
QUESTIONS = [
    ("What does len('Flask') return?", "4", "5", "6", "0", 1),
    ("Which Python type stores unique elements?", "list", "tuple", "set", "str", 2),
    ("Which SQL command reads rows?", "SELECT", "UPDATE", "DROP", "DELETE", 0),
    ("What is 17 % 5 in Python?", "3", "12", "0", "2", 3),
    ("Which HTTP method normally retrieves a web page?", "POST", "GET", "DELETE", "PATCH", 1),
    ("Which symbol starts a Python comment?", "#", "//", "!", "@", 0),
    ("What is the first index of a Python list?", "1", "2", "0", "None", 2),
    ("What does bool([]) return?", "True", "False", "None", "Error", 1),
    ("Which keyword defines a Python function?", "func", "let", "class", "def", 3),
    ("What is 2 ** 3 in Python?", "8", "6", "5", "9", 0),
]


def initialize(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        # The editor labels answers A–D. The stored key is the matching index 0–3.
        db.execute("""CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY,
            prompt TEXT NOT NULL UNIQUE CHECK(length(trim(prompt)) > 0),
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_index INTEGER NOT NULL CHECK(correct_index BETWEEN 0 AND 3)
        )""")


def seed(path):
    with closing(sqlite3.connect(path)) as db, db:
        # The unique prompt prevents a second seed run from duplicating existing examples.
        db.executemany("INSERT OR IGNORE INTO questions VALUES(NULL,?,?,?,?,?,?)", QUESTIONS)


def bank(path):
    with closing(sqlite3.connect(path)) as db:
        db.row_factory = sqlite3.Row
        return [dict(row) for row in db.execute("SELECT * FROM questions ORDER BY id")]


def save(path, qid, prompt, options, key):
    prompt = prompt.strip()
    options = [option.strip() for option in options]
    if not prompt or len(options) != 4 or not all(options):
        raise ValueError("Enter a question and four choices.")
    # Enforce the same limits as the HTML form on the server.
    if len(prompt) > 180 or any(len(option) > 90 for option in options):
        raise ValueError("Question or choice too long.")
    # Compare choices without case differences while preserving their display text.
    if len({option.casefold() for option in options}) != 4 or key not in range(4):
        raise ValueError("Enter four distinct choices and a valid key.")
    # Bind submitted text as SQL parameters so quotes remain part of the question.
    values = [prompt, *options, key]
    with closing(sqlite3.connect(path)) as db, db:
        try:
            if qid is None:
                db.execute("INSERT INTO questions VALUES(NULL,?,?,?,?,?,?)", values)
            else:
                db.execute("""UPDATE questions SET prompt=?,option_a=?,option_b=?,
                           option_c=?,option_d=?,correct_index=? WHERE id=?""", values + [qid])
        except sqlite3.IntegrityError as error:
            raise ValueError("This question already exists.") from error


def delete(path, qid):
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DELETE FROM questions WHERE id=?", (qid,))


def count(path):
    with closing(sqlite3.connect(path)) as db:
        return db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
