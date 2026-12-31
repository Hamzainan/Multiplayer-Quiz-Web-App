"""Round state, server deadlines and scoring."""


class Game:
    def __init__(self, questions, teams, seconds):
        self.questions = questions
        self.teams = teams
        self.seconds = seconds
        self.players = {}
        # Each round has its own mapping from player ID to submitted choice.
        self.answers = [{} for question in questions]
        # The lobby precedes question zero. An index past the last question ends the game.
        self.index = -1
        self.deadline = 0

    def phase(self, now):
        if self.index == -1:
            return "lobby"
        if self.index == len(self.questions):
            return "finished"
        # Close on the exact deadline or as soon as every player has answered.
        if now >= self.deadline or len(self.answers[self.index]) == len(self.players):
            return "review"
        return "playing"

    def advance(self, index, now, on_finish=None):
        # Reject a stale host action, such as a double click on Next.
        if index != self.index or self.phase(now) not in ("lobby", "review"):
            raise ValueError("Refresh the room before advancing.")
        if len(self.players) < (2 if self.teams else 1):
            raise ValueError("More players needed.")
        # Save before leaving review so a failed write can be retried.
        if on_finish is not None and index + 1 == len(self.questions):
            on_finish()
        self.index += 1
        self.deadline = now + self.seconds

    def answer(self, uid, index, choice, now):
        # A delayed form must never answer the next question.
        if index != self.index or self.phase(now) != "playing":
            raise ValueError("Round closed.")
        if uid not in self.players:
            raise ValueError("Unknown player.")
        replies = self.answers[index]
        if uid in replies or choice not in range(4):
            raise ValueError("Invalid or duplicate answer.")
        # Record wrong answers too, so reports distinguish them from skipped questions.
        replies[uid] = choice
        if choice == self.questions[index]["correct_index"]:
            self.players[uid]["score"] += 100
