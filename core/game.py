"""core/game.py - state machine for one QuizNight game.

How to read it: constants and simple data structures first, then the Game class.
Every method has a docstring explaining what it does and why.

Rules for the whole file:
- no network, timers or sleep(): time comes in as the argument `now` (seconds).
  This lets you test the whole game with plain code, without waiting.
- an illegal operation raises GameError and does NOT change the game state
  (all checks first, data changes only at the end).
- no print/input, no AI, no FastAPI.

States:  LOBBY -> QUESTION -> REVEAL -> (QUESTION ...) -> FINISHED
"""
from dataclasses import dataclass, field
from enum import Enum

from core.models import Question
from core.scoring import score
from core.scoreboard import Scoreboard

# ---------- constants: one place to tune after playtests with friends ----------
QUESTION_TIME_LIMIT = 20      # seconds to answer
REVEAL_DURATION = 10          # seconds on the results screen after a question
MAX_PLAYERS = 10
MAX_NAME_LENGTH = 20


class State(Enum):
    LOBBY = "lobby"           # players are joining
    QUESTION = "question"     # a question is running
    REVEAL = "reveal"         # showing the correct answer and the scores
    FINISHED = "finished"     # game over


class GameError(Exception):
    """Operation not allowed in this state, or invalid input."""


# ---------- simple data structures ----------
@dataclass
class Answer:
    choice: int               # 0-3
    answered_at: float        # time measured by the server, not by the browser


@dataclass
class PlayerResult:
    """One row of the results table after a question."""
    player: str
    choice: int | None        # None = the player did not answer
    correct: bool
    gained: int               # points earned in this round
    total: int                # total points after this round
    rank: int                 # place (ties: 1, 2, 2, 4)


@dataclass
class RoundResult:
    """Everything the reveal screen shows after a question."""
    question_index: int
    correct_index: int
    explanation: str
    source_quote: str
    results: list[PlayerResult] = field(default_factory=list)   # best first


def compute_ranks(totals: dict[str, int]) -> dict[str, int]:
    """Turns {player: total points} into {player: place}.

    Ties use Olympic ranking: 1, 2, 2, 4. A player's place is the position of
    the first player with the same total (list.index returns the first match).
    """
    ordered = sorted(totals.values(), reverse=True)
    return {name: ordered.index(total) + 1 for name, total in totals.items()}


class Game:
    def __init__(self, questions: list[Question], host: str,
                 time_limit: int = QUESTION_TIME_LIMIT,
                 reveal_duration: int = REVEAL_DURATION):
        """Creates a room in the LOBBY state. The creator becomes host and first player."""
        if not questions:
            raise GameError("A game needs at least one question")
        self.state = State.LOBBY
        self.questions = questions
        self.time_limit = time_limit
        self.reveal_duration = reveal_duration

        self.scoreboard = Scoreboard()            # who plays and how many points they have
        self.connected: set[str] = set()          # who is online right now (subset of players)
        self.current_index = -1                   # -1 = not started yet
        self.question_started_at: float | None = None
        self.question_ends_at: float | None = None
        self.reveal_ends_at: float | None = None
        self.answers: dict[str, Answer] = {}      # answers to the current question only
        self.last_result: RoundResult | None = None   # to rebuild the screen after a page refresh

        # add_player returns the cleaned-up name, which we use everywhere from now on
        self.host = self.add_player(host)

    # ================= players =================
    @property
    def players(self) -> list[str]:
        """All players in join order. This is NOT the same as `connected`."""
        return list(self.scoreboard.points)

    def add_player(self, name: str) -> str:
        """Adds a player (LOBBY only) and returns their cleaned-up name.

        Order: checks first, data change last. Other players see these names, so
        we reject empty, too long, weird-character and taken names
        (case-insensitive).
        """
        self._require_state(State.LOBBY)
        name = " ".join(name.split())             # trims and collapses whitespace
        if not name:
            raise GameError("Name can't be empty")
        if len(name) > MAX_NAME_LENGTH:
            raise GameError(f"Name is too long (max {MAX_NAME_LENGTH})")
        if not name.isprintable():
            raise GameError("Name contains invalid characters")
        if any(name.casefold() == p.casefold() for p in self.players):
            raise GameError(f"Name '{name}' is already taken")
        if len(self.players) >= MAX_PLAYERS:
            raise GameError("The room is full")
        self.scoreboard.add_player(name)
        return name

    def set_connected(self, name: str, is_connected: bool) -> None:
        """Records that a player is online or offline. The web layer calls this.

        Does not change the game state. We use discard because a double
        disconnect happens on real networks and shouldn't raise.
        """
        if name not in self.scoreboard.points:
            raise GameError(f"Unknown player '{name}'")
        if is_connected:
            self.connected.add(name)
        else:
            self.connected.discard(name)

    # ================= transitions =================
    def start(self, by: str, now: float) -> None:
        """LOBBY -> QUESTION. Only the host can start the game."""
        self._require_state(State.LOBBY)
        if by != self.host:
            raise GameError("Only the host can start the game")
        if len(self.players) < 1:
            raise GameError("Need at least one player")
        self._open_question(now)

    def submit_answer(self, player: str, choice: int, now: float) -> None:
        """Records a player's answer to the current question (QUESTION only).

        Does not close the question, even if this was the last answer. Closing
        is decided by should_close(), which the web layer checks. That is why
        this file contains no timers.
        """
        self._require_state(State.QUESTION)
        if player not in self.scoreboard.points:
            raise GameError(f"Unknown player '{player}'")
        # bool is a subtype of int in Python, so True would pass as 1
        if isinstance(choice, bool) or not isinstance(choice, int) or not 0 <= choice <= 3:
            raise GameError("choice must be a whole number from 0 to 3")
        if player in self.answers:
            raise GameError("You already answered this question")
        if now > self.question_ends_at:
            raise GameError("Time is up")
        self.answers[player] = Answer(choice, now)

    def everyone_answered(self) -> bool:
        """True when every CONNECTED player has answered.

        A player who closed their tab doesn't block everyone else. The
        bool(self.connected) part covers the case where nobody is online: an
        empty set is a subset of everything and the question would close at once.
        """
        return bool(self.connected) and self.connected <= set(self.answers)

    def should_close(self, now: float) -> bool:
        """True when the question must be closed: everyone answered or time ran out."""
        if self.state != State.QUESTION:
            return False
        return self.everyone_answered() or now >= self.question_ends_at

    def close_question(self, now: float) -> RoundResult:
        """QUESTION -> REVEAL. Calculates points and builds the round results.

        Steps: (1) check the question may be closed, (2) calculate points for
        EVERY player (no answer = 0), (3) add them to the scoreboard, (4) work
        out the places, (5) store the round result and change the state.
        """
        self._require_state(State.QUESTION)
        if not self.should_close(now):
            raise GameError("The question is still open")

        q = self.questions[self.current_index]

        gained: dict[str, int] = {}
        for name in self.players:                 # loop over players, not over `connected`
            answer = self.answers.get(name)
            if answer is None:
                gained[name] = 0
                continue
            elapsed = answer.answered_at - self.question_started_at
            gained[name] = score(q.difficulty, self.time_limit, elapsed,
                                 answer.choice == q.correct_index)
        for name, points in gained.items():
            if points:
                self.scoreboard.award_points(name, points)

        totals = dict(self.scoreboard.points)
        ranks = compute_ranks(totals)
        results = [
            PlayerResult(
                player=name,
                choice=self.answers[name].choice if name in self.answers else None,
                correct=name in self.answers and self.answers[name].choice == q.correct_index,
                gained=gained[name],
                total=totals[name],
                rank=ranks[name],
            )
            for name in self.players
        ]
        results.sort(key=lambda r: (r.rank, r.player.casefold()))

        self.last_result = RoundResult(
            question_index=self.current_index,
            correct_index=q.correct_index,
            explanation=q.explanation,
            source_quote=q.source_quote,
            results=results,
        )
        self.reveal_ends_at = now + self.reveal_duration
        self.state = State.REVEAL                 # the state changes last, after everything worked
        return self.last_result

    def next_question(self, now: float, by: str | None = None) -> State:
        """REVEAL -> QUESTION or FINISHED (checks by itself whether questions remain).

        Allowed when the results screen time is over OR the host skips it
        (then pass by=host_name). Returns the new state.
        """
        self._require_state(State.REVEAL)
        if by is not None:
            if by != self.host:
                raise GameError("Only the host can skip the reveal")
        elif now < self.reveal_ends_at:
            raise GameError("The reveal is still running")

        if self.current_index + 1 >= len(self.questions):
            self.state = State.FINISHED
        else:
            self._open_question(now)
        return self.state

    def abort(self, by: str) -> None:
        """Any state -> FINISHED. Host only. Calling it twice breaks nothing."""
        if by != self.host:
            raise GameError("Only the host can end the game")
        self.state = State.FINISHED

    # ================= read-only views =================
    def public_question(self) -> dict:
        """The current question in a form that is safe for the browser.

        This is the only way a question reaches players. It NEVER contains
        correct_index, the explanation or the quote: anything sent to the
        browser can be read in developer tools.
        """
        self._require_state(State.QUESTION)
        q = self.questions[self.current_index]
        return {
            "index": self.current_index,
            "total": len(self.questions),
            "text": q.question,
            "choices": list(q.choices),
            "difficulty": q.difficulty,
            "ends_at": self.question_ends_at,
        }

    def time_left(self, now: float) -> float:
        """Seconds left until the question ends (never below 0)."""
        if self.state != State.QUESTION:
            return 0.0
        return max(0.0, self.question_ends_at - now)

    def standings(self) -> list[dict]:
        """Current table: player, points and place, best first."""
        totals = dict(self.scoreboard.points)
        ranks = compute_ranks(totals)
        rows = [{"player": n, "points": p, "rank": ranks[n]} for n, p in totals.items()]
        rows.sort(key=lambda r: (r["rank"], r["player"].casefold()))
        return rows

    # ================= private =================
    def _require_state(self, *allowed: State) -> None:
        """Raises GameError with a clear message if the game state is wrong."""
        if self.state not in allowed:
            wanted = ", ".join(s.value for s in allowed)
            raise GameError(f"Not allowed now (state: {self.state.value}, needed: {wanted})")

    def _open_question(self, now: float) -> None:
        """Shared code for starting a question, used by start() and next_question()."""
        self.current_index += 1
        self.question_started_at = now
        self.question_ends_at = now + self.time_limit
        self.reveal_ends_at = None
        self.answers = {}                         # without this, answers carry over to the next question
        self.state = State.QUESTION