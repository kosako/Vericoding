"""番の人が少なくとも何枚の得点札を持つか。"""

from vericoding.hidden_points import Clue


def at_least(unknown: tuple[Clue, ...], deck: int, known: int) -> int:
    """遊んでいる人は自分を unknown から除き、得点札の枚数を known に渡す。"""
    total = sum(max(0, min(p.hidden, 9 - p.at_end)) for p in unknown)
    return max(0, 5 - deck - total - known)
