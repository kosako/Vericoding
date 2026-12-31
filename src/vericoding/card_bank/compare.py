"""銀行から配るときの誤りを、例とランダムな手で見つけられるか比べる。"""

from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise
from random import Random

from vericoding.card_bank import properties
from vericoding.card_bank.correct import deal
from vericoding.card_bank.faulty import first_come, no_exception, over_bank

Deal = Callable[[int, list[int]], list[int]]
VERSIONS: list[tuple[str, Deal]] = [
    ("正しい版", deal),
    ("そのまま渡す", over_bank),
    ("先頭の人から順に渡す", first_come),
    ("例外を忘れる", no_exception),
]
ENOUGH = [(19, [1, 0, 0, 0]), (10, [2, 1, 0, 0]), (3, [2, 1, 0, 0])]
EACH_CASE = [(3, [2, 1, 0, 0]), (3, [2, 2, 0, 0]), (3, [4, 0, 0, 0])]
CARDS = 19
PEOPLE = 4
MAX_DUE = 2
SEEDS = range(100)


@dataclass(frozen=True)
class Schedule:
    moves: int
    games: int
    random_start: bool

    def label(self) -> str:
        start = "ばらばらの状態から" if self.random_start else "はじめから"
        return f"{start} {self.moves} 手を {self.games:,} 回"


SCHEDULES = [
    Schedule(moves=5, games=200, random_start=False),
    Schedule(moves=100, games=10, random_start=False),
    Schedule(moves=1, games=1000, random_start=True),
]


@dataclass
class Trial:
    """例 1 つか、種 1 つ分の結果。何度破れても 1 回と数える。"""

    counts_failed: bool = False
    rule_failed: bool = False
    exceptions: int = 0


def check_example(distribute: Deal, bank: int, due: list[int]) -> Trial:
    got = distribute(bank, due)
    left = bank - sum(got)
    return Trial(
        counts_failed=not (
            properties.conserves_cards(bank, left, got) and properties.nonnegative(left, got)
        ),
        rule_failed=not properties.follows_rule(bank, due, got),
    )


def random_state(rng: Random) -> tuple[int, list[int]]:
    cuts = sorted(rng.randint(0, CARDS) for _ in range(PEOPLE))
    bank, *hands = [end - start for start, end in pairwise([0, *cuts, CARDS])]
    return bank, hands


def run_trial(distribute: Deal, schedule: Schedule, seed: int) -> Trial:
    rng = Random(seed)
    trial = Trial()
    for _ in range(schedule.games):
        bank, hands = random_state(rng) if schedule.random_start else (CARDS, [0] * PEOPLE)
        for _ in range(schedule.moves):
            kind = rng.choice(("配る", "返す", "渡す"))
            if kind == "配る":
                due = [rng.randint(0, MAX_DUE) for _ in hands]
                got = distribute(bank, due)
                if not properties.follows_rule(bank, due, got):
                    trial.rule_failed = True
                if 0 < bank < sum(due) and sum(n > 0 for n in due) == 1:
                    trial.exceptions += 1
                bank -= sum(got)
                hands = [h + g for h, g in zip(hands, got, strict=True)]
            elif kind == "返す":
                who = rng.randrange(PEOPLE)
                amount = rng.randint(0, hands[who])
                hands[who] -= amount
                bank += amount
            else:
                sender, receiver = rng.sample(range(PEOPLE), 2)
                amount = rng.randint(0, hands[sender])
                hands[sender] -= amount
                hands[receiver] += amount

            if not (
                properties.conserves_cards(CARDS, bank, hands)
                and properties.nonnegative(bank, hands)
            ):
                trial.counts_failed = True
                break
    return trial


def main() -> None:
    rows = []
    for label, examples in [
        (f"足りる場面の例 {len(ENOUGH)} つ", ENOUGH),
        (f"{len(EACH_CASE)} つの場合から例を 1 つずつ", EACH_CASE),
    ]:
        results = [
            [check_example(version, bank, due) for bank, due in examples] for _, version in VERSIONS
        ]
        rows.append((label, results))

    exception_rows = []
    for schedule in SCHEDULES:
        results = []
        for _, version in VERSIONS:
            trials = [run_trial(version, schedule, seed) for seed in SEEDS]
            results.append(trials)
            if version is deal:
                counts = [trial.exceptions for trial in trials]
                exception_rows.append(
                    (schedule.label(), counts.count(0), sum(counts) / len(counts))
                )
        rows.append((schedule.label(), results))

    print("例では、約束を破った例の数を示します。")
    print(
        f"乱数では、種 {SEEDS[0]}〜{SEEDS[-1]} の {len(SEEDS)} 回中、約束を破った回数を示します。"
    )
    print(f"乱数で調べる条件は {PEOPLE} 人、カード {CARDS} 枚、1 人あたり 0〜{MAX_DUE} 枚です。")
    for check_rule in (True, False):
        print()
        print("配り方の約束も調べた場合" if check_rule else "枚数の約束 2 つだけで調べた場合")
        print("調べ方", *(name for name, _ in VERSIONS), sep=" | ")
        for label, results in rows:
            failures = [
                sum(t.counts_failed or (check_rule and t.rule_failed) for t in trials)
                for trials in results
            ]
            print(label, *failures, sep=" | ")

    print()
    print("例外が結果を変える場面（正しい版）")
    print("調べ方 | 一度も出なかった回数 | 1 回あたりの平均")
    for label, missed, mean in exception_rows:
        print(f"{label} | {missed} | {mean:.2f}")

    print()
    print("Dafny の証明はここでは検査していません。")
    print("例外を忘れる版（dafny/card_bank/deal_no_exception.dfy）の検査方法")
    print("uv run python -m vericoding.dafny_check")


if __name__ == "__main__":
    main()
