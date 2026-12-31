# Quiz Rally — Multiplayer Quiz Web App

**SE307 Programming with Python, Fall 2026–27**
Topic SE307-20 · Group of four
Agreed extra feature — Team Battle with alternating team allocation and mean scores
[Project repository](https://github.com/Hamzainan/Multiplayer-Quiz-Web-App)

## Project overview

Quiz Rally helps a teacher see why a class lost points. Two questions can have the same success rate even when players chose a wrong answer on one and ran out of time on the other. The application shows these outcomes separately.

Teachers can add, edit and delete questions, choose a time limit and host a live quiz. Players enter a six-digit room code, choose a fictional alias and answer from their own browser sessions. Teachers can review completed games, compare response charts and download a CSV containing scores, team means and question statistics.

**English presentation on Google Drive** — Recording and link pending.

![Quiz Rally home page with room code and alias fields](images/home.png)

## Team and contributions

| Member | GitHub | Assigned module and tests | Scope |
|---|---|---|---|
| Muhammed Hasan Selçuk | [@hasanslck](https://github.com/hasanslck) | [rooms.py](rooms.py) · [Tests](tests/test_rooms.py) | Generate room codes, validate aliases, admit players alternate team assignments and distinguish aliases in shared browser sessions. |
| Aysu Beyza Aksüllü | [@ayssub](https://github.com/ayssub) | [questions.py](questions.py) · [Tests](tests/test_questions.py) | Define the SQLite schema, seed examples, validate choices and manage question edits and store completed games in [history.py](history.py) with [archive tests](tests/test_history.py). |
| Kerem Üçkardeş | [@Tribros34](https://github.com/Tribros34) | [game.py](game.py) · [Tests](tests/test_game.py) | Manage round transitions, enforce deadlines, reject duplicate answers award points and coordinate saving the last round. |
| Hamza İnan | [@Hamzainan](https://github.com/Hamzainan) | [analytics.py](analytics.py) · [Tests](tests/test_analytics.py) | Rank players, compare team means, compute question statistics prepare chart data and export CSV. |

The table describes assigned responsibilities for the shared AI-assisted project. Hamza İnan created the original repository.

## How to install and run

### Local application in VS Code or a terminal

Use Python 3.9 or later. Open a terminal in the extracted project folder containing app.py. The following commands use macOS or Linux. Windows activation commands are below.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app app init-db
python -m flask --app app seed
python -m unittest -v
python -m flask --app app run --port 5050
```

On Windows use `py -m venv .venv` then `.venv\Scripts\activate.bat` in Command Prompt. If 5050 is busy, use another free port and adjust the URL. Seed once for a new database. Running seed later can restore removed examples.

1. Visit [the home page](http://127.0.0.1:5050/) on the host computer. Open Teacher studio, finish editing and then select questions. Saving resets the selection.
2. Choose 10, 20 or 30 seconds. Enable Team Battle for two or more players. Create the room.
3. For a single-computer demo, open the home page in a new tab for each player. Use a different alias in each tab. Duplicating a player page keeps the same player. Use separate browser profiles for privacy. Enter the code and a fictional alphanumeric alias of 1–16 characters.
4. Start the quiz. Correct answers earn 100 points. Wrong or missing answers earn zero. When everyone has answered or time expires, advance to the next question.
5. Select **Show results** to save the game. Download the CSV immediately or reopen it later from **Teacher studio → Game history**. Stop with Ctrl+C.

For a trusted classroom network only, append `--host 0.0.0.0` to the run command. Keep the host on 127.0.0.1 and let players use the computer's LAN address and port. Any local browser can edit the bank. Use one process without a reverse proxy. Never expose this development server publicly. Restarting clears browser sessions and live rooms. The question bank and saved reports remain available.

## Design and implementation

### Teacher studio and question storage

Each SQLite row contains a unique prompt, four choices and a correct index from 0 to 3. The editor maps these indices to A through D. It rejects blank entries and choices that only differ in capitalization. The server enforces a maximum of 180 characters per prompt and 90 per choice. SQL parameters keep submitted text separate from query syntax.

Creating a room copies the selected rows. Editing or deleting a question later cannot change the correct answer in an active game.

![Teacher studio with two questions selected and Team Battle enabled](images/studio.png)

### Round lifecycle

| Phase | What happens | When it ends |
|---|---|---|
| Lobby | Each player joins once. Classic needs one player and Team Battle needs two. | The host starts the game. |
| Playing | The server accepts one answer per player for the current question. | All players respond or the timer reaches zero. |
| Review | Players see the answer key and their own outcome. | The host advances. |
| Finished | Players see the winners and the host can export the results. | The live room closes on restart. Its report stays in Game history. |

The browser refreshes the room about once a second. Flask checks a monotonic server clock each time it receives an answer. An answer arriving exactly at the deadline is late. The session ID and the alias in the player URL identify each player and a question index prevents a delayed request from answering the next question. A lock protects simultaneous updates.

Correct answers earn 100 points regardless of speed. Incorrect and missing answers earn zero. Players receive immediate feedback on their own choices. When the round closes, the review highlights the correct option. Players tied for the highest score share first place.

![Mint chose A and the review shows B as the correct answer](images/review.png)

### Team Battle

The agreed four-member extension assigns players alternately to Coral and Indigo. Each team's score is the sum of its player scores divided by its player count. For example, Coral scores 100 and 0 while Indigo has one player with 100. Both totals are 100, but the means are 50 and 100, so Indigo wins. Equal means produce a draw.

### Game history and success charts

Select **Show results** after the last question to save the game in SQLite. If the database is busy, go back and retry. Refreshing a results page does not create another record. Existing installations add the history table automatically on startup.

Open **Teacher studio → Game history** to browse the newest games first, ten per page. Select a game to see its final leaderboard, team averages if enabled, and question charts. Each game has its own record even if a six-digit code is reused. Editing a question later leaves saved reports and CSV files unchanged.

Each bar shows correct answers in green, wrong answers in red and blanks in gray. The labels give exact counts. Overall success is calculated as `100 × correct answers ÷ (players × questions)`. Each player has one opportunity per question, including timeouts.

![Saved game with response charts and a final leaderboard](images/history.png)

## Reproducible demonstration and results

Use a clean seeded bank, the first two questions, Team Battle and ten seconds per question. Join as Sky first and Mint second. Sky selects B then C. Mint selects A on the first question and skips the second. Advance after each review.

| Question | Correct | Wrong | Blank | Success |
|---|---:|---:|---:|---:|
| What does `len('Flask')` return? | 1 | 1 | 0 | 50% |
| Which Python type stores unique elements? | 1 | 0 | 1 | 50% |

Sky earned 200 for Coral and Mint earned 0 for Indigo. Success is the number of correct responses divided by **all players** in the room, expressed as a percentage. Counting only submitted answers would make the second result appear to be 100%. The teacher can use the separate blank count to decide whether to revisit a concept or allow more reading time.

![Host results with the team winner, final scores and response counts](images/results.png)

## Testing

All 28 automated tests passed with Python 3.9.6 and Flask 3.1.3. The tests use temporary databases or in-memory rooms. Run `python -m unittest -v` from the project root or use one of the commands below.

| Command | Coverage | Passed |
|---|---|---:|
| `python -m unittest -v tests.test_rooms` | Codes, collisions, aliases, rejoining, tab identity and team assignment | 6/6 |
| `python -m unittest -v tests.test_questions` | Initialization, database availability, keys and length limits | 4/4 |
| `python -m unittest -v tests.test_game` | Ten-question tie, isolated rooms, invalid answers, deadlines and final save retries | 5/5 |
| `python -m unittest -v tests.test_analytics` | Ranking, averages, blank responses, CSV quoting and report data | 5/5 |
| `python -m unittest -v tests.test_flow` | [Flask integration](tests/test_flow.py), editing, feedback, permissions, shared tabs, exports and archive recovery | 7/7 |
| `python -m unittest -v tests.test_history` | Reused room codes and pagination | 1/1 |

A browser test used three tabs in one Chrome session on a Mac. The host and both players completed the demonstration above. The downloaded CSV matched the expected scores and both sets of counts. The saved report and timeout screen also fit a 390 × 844 pixel viewport. Physical phones and Wi-Fi latency remain untested.

## Project files

The role-specific Python modules and their tests are linked in the team table.

| Shared file or folder | Purpose |
|---|---|
| [app.py](app.py) | Flask application factory, CLI commands, routes, session checks and room locking |
| [requirements.txt](requirements.txt) | Pinned application dependency |
| [templates/main.html](templates/main.html) | Jinja views for the host and players |
| [static/live.js](static/live.js) and [static/style.css](static/style.css) | Room refresh and responsive presentation |
| [tests/](tests/) | Unit tests and integration tests |
| [images/](images/) | Screens captured during the demonstration |

## Data

| Source | Contents | Terms |
|---|---|---|
| [questions.py](questions.py) | Ten original AI-assisted practice questions with four choices each | Created for this coursework. No external dataset licence applies. |
| [Local demonstration](images/review.png) | Synthetic aliases and answers | Generated for testing. No real student records. |

Use fictional aliases only. The question bank and completed reports are stored in `instance/quiz.db`. Reports retain aliases, scores, question text, aggregate counts, UTC timestamps, room codes and CSV data until the database is removed. No session IDs are archived. Any local browser can view saved reports. Remote players cannot browse history. Do not put personal information or passwords into the application.

## Limitations and next steps

Unfinished games live in memory and cannot resume after a restart. A disconnected player still counts toward the class total. Browser polling can show an older countdown briefly, but the server decides whether a response is on time. The studio trusts local access. Before a wider deployment, the application would need authenticated host access, persistent room state and a reconnection policy.

## External code, libraries and AI tools

| Tool or source | Purpose | Where |
|---|---|---|
| Flask 3.1.3 and Jinja | Routing, signed sessions and HTML rendering | app.py, templates/ |
| Python standard library | SQLite, timers, locking, CSV and automated tests | Python modules and tests/ |
| OpenAI Codex | Codex assisted with code, debugging, tests and documentation. It implemented the shared-tab and saved-report updates, including charts, and prepared commits grouped by assigned responsibilities. | Development and verification |
| Playwright with Chrome | Automated the local browser demonstration and captured screens | Test evidence |

The application does not call an AI service during play. No external question bank or copied third-party application code is used.
