import random

import pytest

from vericoding.card_bank import compare
from vericoding.card_bank.faulty import no_exception


def test_fixed_examples() -> None:
    assert compare.ENOUGH == [(19, [1, 0, 0, 0]), (10, [2, 1, 0, 0]), (3, [2, 1, 0, 0])]
    assert compare.EACH_CASE == [(3, [2, 1, 0, 0]), (3, [2, 2, 0, 0]), (3, [4, 0, 0, 0])]


def test_rule_failure_alone_does_not_end_the_game() -> None:
    schedule = compare.Schedule(moves=100, games=1, random_start=False)
    trial = compare.run_trial(no_exception, schedule, seed=0)
    assert trial.rule_failed
    assert not trial.counts_failed
    assert trial.exceptions == 2


def test_comparison_results(capsys: pytest.CaptureFixture[str]) -> None:
    state = random.getstate()
    compare.main()
    assert random.getstate() == state
    output = capsys.readouterr().out
    assert "種 0〜99 の 100 回中" in output
    assert "4 人、カード 19 枚、1 人あたり 0〜2 枚" in output
    assert [line for line in output.splitlines() if "|" in line] == [
        "調べ方 | 正しい版 | そのまま渡す | 先頭の人から順に渡す | 例外を忘れる",
        "足りる場面の例 3 つ | 0 | 0 | 0 | 0",
        "3 つの場合から例を 1 つずつ | 0 | 2 | 1 | 1",
        "はじめから 5 手を 200 回 | 0 | 82 | 81 | 1",
        "はじめから 100 手を 10 回 | 0 | 100 | 100 | 90",
        "ばらばらの状態から 1 手を 1,000 回 | 0 | 100 | 100 | 93",
        "調べ方 | 正しい版 | そのまま渡す | 先頭の人から順に渡す | 例外を忘れる",
        "足りる場面の例 3 つ | 0 | 0 | 0 | 0",
        "3 つの場合から例を 1 つずつ | 0 | 2 | 0 | 0",
        "はじめから 5 手を 200 回 | 0 | 82 | 0 | 0",
        "はじめから 100 手を 10 回 | 0 | 100 | 0 | 0",
        "ばらばらの状態から 1 手を 1,000 回 | 0 | 100 | 0 | 0",
        "調べ方 | 一度も出なかった回数 | 1 回あたりの平均",
        "はじめから 5 手を 200 回 | 99 | 0.01",
        "はじめから 100 手を 10 回 | 10 | 2.08",
        "ばらばらの状態から 1 手を 1,000 回 | 7 | 2.75",
    ]
    assert "dafny/card_bank/deal_no_exception.dfy" in output
    assert "uv run python -m vericoding.dafny_check" in output
