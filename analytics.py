"""Leaderboard, team scores, response counts and CSV output."""
import csv
import io


def standings(room):
    # Sort a copy by descending score. Tied players keep their joining order.
    return sorted(room.players.values(), key=lambda p: -p["score"])


def averages(room):
    result = {}
    if room.teams:
        for team in ("Coral", "Indigo"):
            scores = [p["score"] for p in room.players.values() if p["team"] == team]
            # Compare means because one team can have an extra member.
            if scores:
                result[team] = round(sum(scores) / len(scores), 2)
    return result


def statistics(room):
    rows = []
    for q, replies in zip(room.questions, room.answers):
        correct = list(replies.values()).count(q["correct_index"])
        wrong = len(replies) - correct
        # A missing response counts toward the denominator but is not an incorrect attempt.
        blank = len(room.players) - len(replies)
        rows.append([q["prompt"], correct, wrong, blank, round(100 * correct / len(room.players), 1)])
    return rows


def results_csv(room):
    output = io.StringIO()
    # The CSV writer escapes commas, quotation marks and line breaks in prompts.
    writer = csv.writer(output)
    writer.writerow(["Alias","Team","Score"])
    for p in room.standings():
        writer.writerow([p["name"], p["team"], p["score"]])
    if room.teams:
        writer.writerow(["Team","Mean score"])
        writer.writerows(room.averages().items())
    writer.writerow(["Question","Correct","Wrong","Blank","Success %"])
    for prompt, *stats in room.statistics():
        writer.writerow(["Q: "+prompt, *stats])
    return output.getvalue()


def report(room):
    """Freeze public results only. Exclude session IDs and answer keys."""
    rows = room.statistics()
    attempts = len(room.players) * len(rows)
    correct = sum(row[1] for row in rows)
    return dict(mode="Team Battle" if room.teams else "Classic",
                players=[p.copy() for p in room.standings()],
                teams=room.averages(), questions=rows,
                success=round(100 * correct / attempts, 1), csv=results_csv(room))
