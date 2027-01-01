"""引き算の答えを、列挙で得た最小とゲームで実際に持つ枚数に照らす。"""

from collections.abc import Callable
from dataclasses import dataclass
from random import Random

from vericoding.hidden_points import Clue, allocations, faulty
from vericoding.hidden_points.correct import at_least
from vericoding.hidden_points.game import Game

SEED = 29
GAMES = 1000
type Estimate = Callable[[tuple[Clue, ...], int, int], int]


@dataclass(frozen=True)
class Version:
    label: str
    estimate: Estimate
    mismatch: bool
    overstatement: bool
    playing: bool = False
    now_in_clues: bool = False


VERSIONS = (
    Version("0 正しい式", at_least, False, False),
    Version("1 いつも 0", faulty.zero, True, False),
    Version("2 伏せ札を無視", faulty.ignore_hidden, True, False),
    Version("3 山を無視", faulty.ignore_deck, True, True),
    Version("4 上限が 10 − 点", faulty.off_by_one, True, False),
    Version("5 式だけ今の点", faulty.use_now, True, True),
    Version("6 両方今の点", faulty.use_now, False, True, now_in_clues=True),
    Version("遊ぶ人の 0", at_least, False, False, playing=True),
    Version("遊ぶ人の 6", faulty.use_now, False, True, playing=True, now_in_clues=True),
)


@dataclass
class Counts:
    scenes: int = 0
    failures: int = 0
    positive: int = 0
    example: str | None = None

    def record(self, answer: int, failed: bool, weight: int) -> None:
        self.scenes += weight
        if answer >= 1:
            self.positive += weight
        if failed:
            self.failures += weight


def describe(p: Clue) -> str:
    return f"番の終わり {p.at_end} 点、今 {p.now} 点、伏せ札 {p.hidden} 枚"


def enumerate_scenes(version: Version) -> Counts:
    counts = Counts()
    for people in allocations.triples(playing=version.playing):
        unknown = people[1:] if version.playing else people
        for case in allocations.cases(
            people, playing=version.playing, use_now=version.now_in_clues
        ):
            answer = version.estimate(unknown, case.deck, case.known)
            counts.record(answer, answer != case.minimum, case.weight)
            if answer != case.minimum and counts.example is None:
                others = " / ".join(describe(p) for p in people)
                own = f"、先頭の人は得点札 {case.known} 枚" if version.playing else ""
                counts.example = (
                    f"ほかの 3 人（{others}）{own}、山 {case.deck} 枚、"
                    f"番の人の伏せ札 {case.minimum} 枚。答え {answer} 枚、最小 {case.minimum} 枚"
                )
    return counts


def game_example(game: Game, viewer: int | None, answer: int) -> str:
    players = []
    for i, p in enumerate(game.clues()):
        role = "（番）" if i == game.turn else "（見る人）" if i == viewer else ""
        actual = game.players[i].hand.count("得点")
        players.append(f"{i + 1} 人目{role} {describe(p)}、うち得点札 {actual} 枚")
    deck = f"山 {len(game.deck)} 枚、うち得点札 {game.deck.count('得点')} 枚"
    return " / ".join(players) + f" / {deck}。答え {answer} 枚"


def simulate() -> list[Counts]:
    results = [Counts() for _ in VERSIONS]
    rng = Random(SEED)
    for _ in range(GAMES):
        game = Game(rng)
        for clues in game.scenes():
            actual = game.players[game.turn].hand.count("得点")
            others = [i for i in range(4) if i != game.turn]
            for viewer in [None, *others]:
                unknown = tuple(clues[i] for i in others if i != viewer)
                known = 0 if viewer is None else game.players[viewer].hand.count("得点")
                for version, counts in zip(VERSIONS, results, strict=True):
                    if version.playing != (viewer is not None):
                        continue
                    answer = version.estimate(unknown, len(game.deck), known)
                    counts.record(answer, answer > actual, 1)
                    if answer > actual and counts.example is None:
                        counts.example = game_example(game, viewer, answer)
    return results


def main() -> int:
    games = simulate()
    examples = []
    deviations = []
    print(f"ゲームは種 {SEED} で {GAMES} 回。遊ぶ人は番の人以外の 3 人の目で数えます。")
    print("書き方 | 列挙の場面 | 食い違い | 1 枚以上 | ゲームの場面 | 言いすぎ | 1 枚以上")
    for version, game in zip(VERSIONS, games, strict=True):
        worlds = enumerate_scenes(version)
        print(
            version.label,
            worlds.scenes,
            worlds.failures,
            worlds.positive,
            game.scenes,
            game.failures,
            game.positive,
            sep=" | ",
        )
        for label, counts in (("食い違い", worlds), ("言いすぎ", game)):
            if counts.example:
                examples.append(f"{version.label} の{label}。{counts.example}")
        observed = bool(worlds.failures), bool(game.failures)
        if observed != (version.mismatch, version.overstatement):
            deviations.append(f"{version.label} は予想と違います。")
    print("", *examples, *deviations, sep="\n")
    return 1 if deviations else 0


if __name__ == "__main__":
    raise SystemExit(main())
