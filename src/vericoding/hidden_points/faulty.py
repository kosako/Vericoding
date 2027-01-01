"""引き算の一か所を変えた版。5 と 6 は同じ式で、列挙の条件だけが違う。"""

from vericoding.hidden_points import Clue


def zero(unknown: tuple[Clue, ...], deck: int, known: int) -> int:
    return 0


def ignore_hidden(unknown: tuple[Clue, ...], deck: int, known: int) -> int:
    total = sum(max(0, 9 - p.at_end) for p in unknown)
    return max(0, 5 - deck - total - known)


def ignore_deck(unknown: tuple[Clue, ...], deck: int, known: int) -> int:
    total = sum(max(0, min(p.hidden, 9 - p.at_end)) for p in unknown)
    return max(0, 5 - total - known)


def off_by_one(unknown: tuple[Clue, ...], deck: int, known: int) -> int:
    total = sum(max(0, min(p.hidden, 10 - p.at_end)) for p in unknown)
    return max(0, 5 - deck - total - known)


def use_now(unknown: tuple[Clue, ...], deck: int, known: int) -> int:
    total = sum(max(0, min(p.hidden, 9 - p.now)) for p in unknown)
    return max(0, 5 - deck - total - known)
