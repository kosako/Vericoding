"""得点札の行き先を全部並べ、手がかりに合う分け方を探す。"""

from collections.abc import Iterator
from functools import cache
from itertools import combinations_with_replacement, product
from typing import NamedTuple

from vericoding.hidden_points import Clue

COUNTS = range(6)
DECK_SIZES = range(8)
# ほかの 3 人、山、番の人の順。伏せ札の内訳は得点札だけを区別する。
WORLDS = tuple(w for w in product(COUNTS, repeat=5) if sum(w) == 5)
UNCHANGED = tuple(Clue(end, end, hidden) for end in range(2, 10) for hidden in COUNTS)
CHANGED = tuple(Clue(p.at_end, p.now + d, p.hidden) for p in UNCHANGED for d in (-2, 2))


def triples(*, playing: bool) -> Iterator[tuple[Clue, Clue, Clue]]:
    """遊んでいる人の目では、先頭の人だけをほかの 2 人と区別する。"""
    if playing:
        for viewer in UNCHANGED:
            for a, b in combinations_with_replacement(UNCHANGED, 2):
                yield viewer, a, b
            for changed, same in product(CHANGED, UNCHANGED):
                yield viewer, changed, same
    else:
        yield from combinations_with_replacement(UNCHANGED, 3)
    # 変化したのが自分のとき。見ているだけなら、変化した人を先頭に置ける。
    for changed in CHANGED:
        for a, b in combinations_with_replacement(UNCHANGED, 2):
            yield changed, a, b


@cache
def allowed(p: Clue, use_now: bool) -> tuple[int, ...]:
    points = p.now if use_now else p.at_end
    return tuple(n for n in COUNTS if n <= p.hidden and points + n < 10)


class Case(NamedTuple):
    known: int
    deck: int
    minimum: int

    @property
    def weight(self) -> int:
        # 番の人の伏せ札が最小未満なら不可能。最小〜5 枚はすべて同じ答え。
        return len(COUNTS) - self.minimum


def cases(people: tuple[Clue, Clue, Clue], *, playing: bool, use_now: bool) -> tuple[Case, ...]:
    a, b, c = (allowed(p, use_now) for p in people)
    return _cases(a, b, c, playing)


@cache
def _cases(
    a: tuple[int, ...], b: tuple[int, ...], c: tuple[int, ...], playing: bool
) -> tuple[Case, ...]:
    """各人が持ち得る枚数が同じなら、山の残りごとの最小も同じ。"""
    results = []
    for known in a if playing else (0,):
        first = (known,) if playing else a
        fits = [
            (in_deck, mine) for x, y, z, in_deck, mine in WORLDS if x in first and y in b and z in c
        ]
        for deck in DECK_SIZES:
            minimum = min((mine for in_deck, mine in fits if in_deck <= deck), default=None)
            if minimum is not None:
                results.append(Case(known, deck, minimum))
    return tuple(results)
