"""Independent coordinate-based rules oracle. No native imports or generated constants."""
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import re
from typing import NamedTuple

# Rows and columns directly from the diagram, split at the central gap.
LINES = tuple(tuple(row.split()) for row in (
    "a7 d7 g7", "b6 d6 f6", "c5 d5 e5", "a4 b4 c4", "e4 f4 g4",
    "c3 d3 e3", "b2 d2 f2", "a1 d1 g1", "a7 a4 a1", "b6 b4 b2",
    "c5 c4 c3", "d7 d6 d5", "d3 d2 d1", "e5 e4 e3", "f6 f4 f2", "g7 g4 g1",
))
POINTS = tuple(x for line in LINES[:8] for x in line)
# Only for the wire boundary. Internal boards are read top to bottom.
WIRE = "a4 a7 d7 g7 g4 g1 d1 a1 b4 b6 d6 f6 f4 f2 d2 b2 c4 c5 d5 e5 e4 e3 d3 c3".split()
WIRE_INDEX = tuple(WIRE.index(x) for x in POINTS)
TRIPLES = [tuple(POINTS.index(x) for x in row) for row in LINES]
NEAR = [set() for _ in POINTS]
PAIRS = [[] for _ in POINTS]
for a, b, c in TRIPLES:
    NEAR[a].add(b)
    NEAR[b].update((a, c))
    NEAR[c].add(b)
    for x, y, z in ((a, b, c), (b, a, c), (c, a, b)):
        PAIRS[x].append((y, z))


class Turn(NamedTuple):
    origin: int | None
    target: int
    victim: int | None = None

    def text(self):
        src = "" if self.origin is None else POINTS[self.origin] + "-"
        cap = "" if self.victim is None else "x" + POINTS[self.victim]
        return src + POINTS[self.target] + cap

    def code(self):
        a = 31 if self.origin is None else WIRE_INDEX[self.origin]
        c = 31 if self.victim is None else WIRE_INDEX[self.victim]
        return a + 32 * WIRE_INDEX[self.target] + 1024 * c


class State(NamedTuple):
    board: str = "." * 24
    white: int = 9
    black: int = 9
    player: str = "w"

    @property
    def enemy(self):
        return "b" if self.player == "w" else "w"

    def reserve(self, player):
        return self.white if player == "w" else self.black

    def total(self, player):
        return self.board.count(player) + self.reserve(player)

    def validate(self):
        if (len(self.board) != 24 or set(self.board) - set(".wb") or
                self.player not in ("w", "b") or
                any(type(v) is not int or v < 0 for v in (self.white, self.black)) or
                not 2 <= self.total(self.player) <= 9 or not 3 <= self.total(self.enemy) <= 9):
            raise ValueError("invalid diagram or material")
        if self.white or self.black:
            if self.player == "w" and self.white != self.black:
                raise ValueError("white placement out of sequence")
            if self.player == "b" and self.black != self.white + 1:
                raise ValueError("black placement out of sequence")
        return self

    def phase(self):
        if self.white or self.black:
            return "place"
        return "fly" if self.board.count(self.player) == 3 else "slide"

    def key(self):
        n = self.white * 2**48 + self.black * 2**52 + (self.player == "b") * 2**56
        for i, piece in enumerate(self.board):
            if piece != ".":
                n += 1 << (WIRE_INDEX[i] + (24 if piece == "b" else 0))
        return n

    def text(self):
        n = self.key()
        return f"{n % 2**24:06x}/{n // 2**24 % 2**24:06x}/{self.white}{self.black}/{self.player}"

    @classmethod
    def parse(cls, text):
        if text == "start":
            return cls()
        if not re.fullmatch(r"[a-fA-F0-9]{6}/[a-fA-F0-9]{6}/[0-9]{2}/[wb]", text):
            raise ValueError("bad syntax")
        w, b, hands, side = text.split("/")
        white, black = int(w, 16), int(b, 16)
        if white & black:
            raise ValueError("overlap")
        cells = "".join("w" if white & 2**i else "b" if black & 2**i else "." for i in WIRE_INDEX)
        return cls(cells, int(hands[0]), int(hands[1]), side).validate()

    def closures(self, turn):
        return sum(turn.origin not in pair and self.board[pair[0]] == self.player
                   and self.board[pair[1]] == self.player for pair in PAIRS[turn.target])

    def turns(self):
        if self.total(self.player) < 3:
            return []
        phase = self.phase()
        empty = [i for i, piece in enumerate(self.board) if piece == "."]
        origins = ([None] if phase == "place" else
                   [i for i, piece in enumerate(self.board) if piece == self.player])
        victims = None
        actions = []
        for origin in origins:
            cells = list(self.board)
            if origin is not None:
                cells[origin] = "."
            for target in empty:
                if phase == "slide" and target not in NEAR[origin]:
                    continue
                closes = any(cells[a] == cells[b] == self.player for a, b in PAIRS[target])
                if closes and victims is None:
                    protected = set()
                    for a, b, c in TRIPLES:
                        if cells[a] == cells[b] == cells[c] == self.enemy:
                            protected.update((a, b, c))
                    enemies = [i for i, x in enumerate(cells) if x == self.enemy]
                    victims = [i for i in enemies if i not in protected] or enemies
                if closes and victims:
                    actions.extend(Turn(origin, target, v) for v in victims)
                else:
                    actions.append(Turn(origin, target))
        return actions

    def after(self, turn):
        """Copy a generated complete turn. Use play() for external moves."""
        cells = list(self.board)
        if turn.origin is not None:
            cells[turn.origin] = "."
        cells[turn.target] = self.player
        if turn.victim is not None:
            cells[turn.victim] = "."
        return State("".join(cells), self.white - (turn.origin is None and self.player == "w"),
                     self.black - (turn.origin is None and self.player == "b"), self.enemy)

    def status(self, turns=None):
        if self.total(self.player) < 3:
            return 1
        return 0 if (self.turns() if turns is None else turns) else 2


@dataclass(frozen=True)
class Game:
    state: State = State()
    limits: tuple[int, int] = (0, 0)
    quiet: int = 0
    previous: tuple[State, ...] = ()

    def __post_init__(self):
        self.state.validate()
        if any(type(n) is not int or not 0 <= n < 2**32 for n in self.limits) or len(self.limits) != 2 or self.limits[1] == 1:
            raise ValueError("invalid draw policy")

    def occurrences(self):
        return self.previous.count(self.state) + 1

    def status(self, turns=None):
        decisive = self.state.status(turns)
        if decisive:
            return decisive
        q, r = self.limits
        if r and self.occurrences() >= r:
            return 3
        return 4 if q and self.quiet >= q else 0

    def next(self, turn):
        quiet = self.quiet + 1 if turn.origin is not None and turn.victim is None else 0
        return Game(self.state.after(turn), self.limits, quiet, self.previous + (self.state,))

    def play(self, turn):
        legal = self.state.turns()
        if self.status(legal) or turn not in legal:
            raise ValueError("illegal turn")
        return self.next(turn)


def perft(root, depth, leaf=False):
    """Count complete paths and last-ply events, collapsing only history-free transpositions."""
    @lru_cache(maxsize=16384)
    def visit(game, d):
        if d == 0:
            return Counter(nodes=1)
        p = game.state
        moves = p.turns()
        if game.status(moves):
            return Counter(nodes=int(leaf), early=int(leaf))
        if d == 1:
            result = Counter(nodes=len(moves))
            result[{"place": "placements", "slide": "slides", "fly": "flights"}[p.phase()]] = len(moves)
            for turn in moves:
                n = p.closures(turn)
                result["captures"] += turn.victim is not None
                result["mills"] += n > 0
                result["doubles"] += n == 2
            return result
        result = Counter()
        for turn in moves:
            child = game.next(turn) if any(game.limits) else Game(p.after(turn))
            result.update(visit(child, d - 1))
        return result

    counts = visit(root, depth)
    visit.cache_clear()
    return counts
