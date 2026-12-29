"""割り勘を途中で打ち切る誤りが、例と乱数で何件見つかるかを比べる。"""

from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from random import Random

from vericoding.split_bill import properties
from vericoding.split_bill.correct import split_bill
from vericoding.split_bill.faulty import capped_at_20, capped_at_50

Split = Callable[[int, int], list[int]]
EXAMPLES = [(100, 3), (99, 3), (101, 3), (2, 5), (1000, 4)]
CHECKS = [
    ("人数分ある", properties.has_one_share_per_person),
    ("足すと合計", properties.adds_up_to_total),
    ("差は最大 1 円", properties.differs_by_at_most_one_yen),
    ("前の人は後ろの人より少なく払わない", properties.earlier_never_pays_less),
]


def broken_properties(total: int, people: int, shares: list[int]) -> list[str]:
    return [name for name, holds in CHECKS if not holds(total, people, shares)]


def count_failures(split: Split, bills: Iterable[tuple[int, int]]) -> int:
    """複数の性質が破れても、入力 1 通りにつき 1 件と数える。"""
    return sum(
        bool(broken_properties(total, people, split(total, people))) for total, people in bills
    )


def random_bills(*, size: int, max_people: int, seed: int) -> Iterator[tuple[int, int]]:
    rng = Random(seed)
    for _ in range(size):
        yield rng.randint(0, 10_000), rng.randint(1, max_people)


def show_example(split: Split, total: int, people: int) -> None:
    shares = split(total, people)
    amounts = "、".join(f"{yen:,} 円が {n} 人分" for yen, n in Counter(shares).items())
    broken = broken_properties(total, people, shares)
    print(f"{total:,} 円を {people} 人で割ると、{amounts}で合計 {sum(shares):,} 円。")
    print("破れた性質", "、".join(broken))


def main() -> None:
    print("20 人で打ち切る版")
    print(f"例 {len(EXAMPLES)} つで {count_failures(capped_at_20, EXAMPLES)} 件")
    narrow = [
        count_failures(capped_at_20, random_bills(size=10_000, max_people=10, seed=seed))
        for seed in range(1, 21)
    ]
    print(f"10,000 通り、1〜10 人（種 1〜20）で {len(narrow)} 回中 {narrow.count(0)} 回が 0 件")
    wide = [
        count_failures(capped_at_20, random_bills(size=100, max_people=30, seed=seed))
        for seed in range(1000)
    ]
    print(f"100 通り、1〜30 人（種 0）で {wide[0]} 件")
    print(
        f"100 通り、1〜30 人（種 0〜999）で {len(wide):,} 回中 "
        f"{sum(n > 0 for n in wide):,} 回が 1 件以上。最少は {min(wide)} 件"
    )
    show_example(capped_at_20, 2100, 21)

    controls = list(random_bills(size=10_000, max_people=30, seed=7))
    print(f"{len(controls):,} 通り、1〜30 人（種 7）")
    for name, split in [("正しい版", split_bill), ("50 人で打ち切る版", capped_at_50)]:
        print(f"{name}で {count_failures(split, controls)} 件")
    show_example(capped_at_50, 5100, 51)

    print("Dafny の証明はここでは検査していません。")
    print("20 人で打ち切る版（dafny/split_bill/split_capped.dfy）の検査方法")
    print("uv run python -m vericoding.dafny_check")


if __name__ == "__main__":
    main()
