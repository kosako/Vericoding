"""mutmut 3.10.0 の番号順に、変更した行と見逃した組を記録する。"""

import difflib
import inspect
from collections.abc import Callable
from dataclasses import dataclass

from vericoding.split_bill import correct, properties


@dataclass(frozen=True)
class Change:
    before: str
    after: str
    missed: tuple[int, ...] = ()


DIVIDE = "base, remainder = divmod(total, people)"
SHARES = "return [base + 1] * remainder + [base] * (people - remainder)"
TOTAL = "return sum(shares) == total"
GAP = "return max(shares, default=0) - min(shares, default=0) <= 1"
ORDER = "return all(earlier >= later for earlier, later in pairwise(shares))"
MISSED_DEFAULT = (1, 2, 3, 4)

CHANGES: dict[Callable[..., object], list[Change]] = {
    correct.split_bill: [
        Change(DIVIDE, "base, remainder = None"),
        Change(DIVIDE, "base, remainder = divmod(None, people)"),
        Change(DIVIDE, "base, remainder = divmod(total, None)"),
        Change(DIVIDE, "base, remainder = divmod(people)"),
        Change(DIVIDE, "base, remainder = divmod(total, )"),
        Change(SHARES, "return [base + 1] * remainder - [base] * (people - remainder)"),
        Change(SHARES, "return [base + 1] / remainder + [base] * (people - remainder)"),
        Change(SHARES, "return [base - 1] * remainder + [base] * (people - remainder)", (1,)),
        Change(SHARES, "return [base + 2] * remainder + [base] * (people - remainder)", (1,)),
        Change(SHARES, "return [base + 1] * remainder + [base] / (people - remainder)"),
        Change(SHARES, "return [base + 1] * remainder + [base] * (people + remainder)", (1,)),
    ],
    properties.has_one_share_per_person: [
        Change("return len(shares) == people", "return len(shares) != people"),
    ],
    properties.adds_up_to_total: [
        Change(TOTAL, "return sum(None) == total"),
        Change(TOTAL, "return sum(shares) != total"),
    ],
    properties.differs_by_at_most_one_yen: [
        Change(GAP, "return max(shares, default=0) + min(shares, default=0) <= 1"),
        Change(GAP, "return max(None, default=0) - min(shares, default=0) <= 1"),
        Change(
            GAP, "return max(shares, default=None) - min(shares, default=0) <= 1", MISSED_DEFAULT
        ),
        Change(GAP, "return max(default=0) - min(shares, default=0) <= 1"),
        Change(GAP, "return max(shares, ) - min(shares, default=0) <= 1", MISSED_DEFAULT),
        Change(GAP, "return max(shares, default=1) - min(shares, default=0) <= 1", MISSED_DEFAULT),
        Change(GAP, "return max(shares, default=0) - min(None, default=0) <= 1"),
        Change(
            GAP, "return max(shares, default=0) - min(shares, default=None) <= 1", MISSED_DEFAULT
        ),
        Change(GAP, "return max(shares, default=0) - min(default=0) <= 1"),
        Change(GAP, "return max(shares, default=0) - min(shares, ) <= 1", MISSED_DEFAULT),
        Change(GAP, "return max(shares, default=0) - min(shares, default=1) <= 1", MISSED_DEFAULT),
        Change(GAP, "return max(shares, default=0) - min(shares, default=0) < 1", (1,)),
        Change(GAP, "return max(shares, default=0) - min(shares, default=0) <= 2", (1, 2, 3)),
    ],
    properties.earlier_never_pays_less: [
        Change(ORDER, "return all(None)"),
        Change(ORDER, "return all(earlier > later for earlier, later in pairwise(shares))"),
        Change(ORDER, "return all(earlier >= later for earlier, later in pairwise(None))"),
    ],
}


@dataclass(frozen=True)
class Mutation:
    function: Callable[..., object]
    change: Change

    def answer(self, group: int) -> str:
        if group == 5 and self.function in (
            properties.differs_by_at_most_one_yen,
            properties.earlier_never_pays_less,
        ):
            return "no tests"
        return "survived" if group in self.change.missed else "killed"

    def diff(self) -> str:
        # show は関数の先頭を 1 行目とする。前後の行と変更位置も含めて比べる。
        path = "src/" + self.function.__module__.replace(".", "/") + ".py"
        source = inspect.getsource(self.function).splitlines()
        changed = source.copy()
        index = source.index("    " + self.change.before)
        changed[index] = "    " + self.change.after
        return "\n".join(difflib.unified_diff(source, changed, path, path, lineterm=""))


EXPECTED = {
    f"{function.__module__}.x_{function.__name__}__mutmut_{number}": Mutation(function, change)
    for function, changes in CHANGES.items()
    for number, change in enumerate(changes, 1)
}
