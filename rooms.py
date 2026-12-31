"""Room creation, ownership and player admission."""
import secrets

import analytics
from game import Game


# A room adds a host and a roster to the shared round logic.
class Room(Game):
    def __init__(self, questions, teams, seconds, owner=None):
        super().__init__(questions, teams, seconds)
        self.owner = owner

    def join(self, uid, name):
        if self.index != -1:
            raise ValueError("This game has already started.")
        if uid == self.owner:
            raise ValueError("Play from another browser profile.")
        # Reopening the same alias in this browser keeps the original player.
        if uid in self.players:
            return
        if not name.isalnum() or len(name) > 16:
            raise ValueError("Use 1–16 letters or digits for your alias.")
        if any(p["name"].casefold() == name.casefold() for p in self.players.values()):
            raise ValueError("That alias is taken.")
        # Alternating assignments keep team sizes within one player of each other.
        team = ["Coral", "Indigo"][len(self.players) % 2] if self.teams else ""
        self.players[uid] = dict(name=name, team=team, score=0)

    def standings(self):
        return analytics.standings(self)

    def averages(self):
        return analytics.averages(self)

    def statistics(self):
        return analytics.statistics(self)


def create_room(rooms, owner, selected, teams, seconds):
    if not selected or seconds not in (10, 20, 30):
        raise ValueError("Choose questions and a valid timer.")
    # Retry a six-digit code if it already belongs to a room.
    while True:
        code = str(secrets.randbelow(900000) + 100000)
        if code not in rooms:
            rooms[code] = Room(selected, teams, seconds, owner)
            return code


def join_room(rooms, code, uid, name):
    if len(code) != 6 or not code.isdigit() or code not in rooms:
        raise ValueError("Room not found.")
    rooms[code].join(uid, name.strip())


def player_key(session_id, alias):
    """Keep each tab's alias tied to the browser that joined the room."""
    return session_id, alias.strip().casefold()
