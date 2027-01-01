"""伏せた得点札の枚数を、見える点と札から推定する実験。"""

from typing import NamedTuple


class Clue(NamedTuple):
    at_end: int
    now: int
    hidden: int
