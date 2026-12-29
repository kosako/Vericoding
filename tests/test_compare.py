import pytest

from vericoding.split_bill import compare
from vericoding.split_bill.correct import split_bill
from vericoding.split_bill.faulty import capped_at_20, capped_at_50


def test_comparison_results(capsys: pytest.CaptureFixture[str]) -> None:
    compare.main()
    output = capsys.readouterr().out
    lines = output.splitlines()
    assert "例 5 つで 0 件" in output
    assert "10,000 通り、1〜10 人（種 1〜20）で 20 回中 20 回が 0 件" in lines
    assert "100 通り、1〜30 人（種 0）で 41 件" in lines
    assert "100 通り、1〜30 人（種 0〜999）で 1,000 回中 1,000 回が 1 件以上。最少は 19 件" in lines
    assert "10,000 通り、1〜30 人（種 7）" in lines
    assert "正しい版で 0 件" in output
    assert "50 人で打ち切る版で 0 件" in output
    assert "合計 2,000 円" in output
    assert "合計 5,000 円" in output
    assert output.count("人数分ある、足すと合計") == 2
    assert "ここでは検査していません" in output
    assert "dafny/split_bill/split_capped.dfy" in output
    assert "uv run python -m vericoding.dafny_check" in output


@pytest.mark.parametrize(("split", "cap"), [(capped_at_20, 20), (capped_at_50, 50)])
def test_first_bill_above_cap(split: compare.Split, cap: int) -> None:
    assert split(101, cap) == split_bill(101, cap)
    people = cap + 1
    total = 100 * people
    shares = split(total, people)
    assert shares == [100] * cap
    assert compare.broken_properties(total, people, shares) == ["人数分ある", "足すと合計"]
    assert compare.count_failures(split, [(total, people)]) == 1


def test_missing_zero_yen_share_also_counts() -> None:
    assert compare.count_failures(capped_at_20, [(0, 21)]) == 1


def test_control_bills_repeat_for_the_same_seed() -> None:
    bills = list(compare.random_bills(size=10_000, max_people=30, seed=7))
    assert len(bills) == 10_000
    assert {people for _, people in bills} == set(range(1, 31))
    assert bills == list(compare.random_bills(size=10_000, max_people=30, seed=7))
