"""資源と盤を省き、各自が毎回 1 手だけ行うゲーム。"""

from collections.abc import Iterator
from dataclasses import dataclass, field
from random import Random

from vericoding.hidden_points import Clue

CARDS = ["騎士"] * 14 + ["得点"] * 5 + ["その他"] * 6


@dataclass
class Player:
    building: int = 2
    road: int = 2
    at_end: int = 2
    hand: list[str] = field(default_factory=list)
    played: list[str] = field(default_factory=list)


class Game:
    def __init__(self, rng: Random) -> None:
        self.rng = rng
        self.deck = CARDS.copy()
        rng.shuffle(self.deck)
        self.players = [Player() for _ in range(4)]
        self.turn = 0
        self.longest: int | None = None
        self.army: int | None = None

    def visible(self, who: int) -> int:
        return self.players[who].building + 2 * (who == self.longest) + 2 * (who == self.army)

    def won(self) -> bool:
        return self.visible(self.turn) + self.players[self.turn].hand.count("得点") >= 10

    def update_road(self) -> None:
        length = max(p.road for p in self.players)
        leaders = [i for i, p in enumerate(self.players) if p.road == length and length >= 5]
        if self.longest not in leaders:
            self.longest = leaders[0] if len(leaders) == 1 else None

    def play(self, card: str) -> None:
        if card == "得点":
            raise ValueError("得点札は使えません")
        player = self.players[self.turn]
        player.hand.remove(card)
        player.played.append(card)
        if card == "騎士":
            previous = 2 if self.army is None else self.players[self.army].played.count("騎士")
            if player.played.count("騎士") > previous:
                self.army = self.turn

    def move(self) -> None:
        player = self.players[self.turn]
        # 1 手で番を終えるため、手元の札はすべて前の番までに引いたもの。
        playable = [card for card in player.hand if card != "得点"]
        targets = [p for i, p in enumerate(self.players) if i != self.turn and p.road >= 2]
        moves = []
        if self.deck:
            moves.extend(["引く"] * 5)
        if playable:
            moves.extend(["使う"] * 4)
        if player.road < 15:
            moves.extend(["伸ばす"] * 4)
        if player.building < 13:
            moves.append("建てる")
            if targets:
                moves.append("建てて切る")

        move = self.rng.choice(moves)
        if move == "引く":
            player.hand.append(self.deck.pop())
        elif move == "使う":
            self.play(self.rng.choice(playable))
        elif move == "伸ばす":
            player.road += 1
            self.update_road()
        else:
            player.building += 1
            if move == "建てて切る":
                target = self.rng.choice(targets)
                target.road = self.rng.randrange(1, target.road)
                self.update_road()

    def scenes(self) -> Iterator[tuple[Clue, ...]]:
        """手の直後と番の交代直後に止まる。どちらでも勝ちが決まる。"""
        while not self.won():
            self.move()
            yield self.clues()
            if self.won():
                return
            self.players[self.turn].at_end = self.visible(self.turn)
            self.turn = (self.turn + 1) % len(self.players)
            yield self.clues()

    def clues(self) -> tuple[Clue, ...]:
        return tuple(
            Clue(p.at_end, self.visible(i), len(p.hand)) for i, p in enumerate(self.players)
        )
