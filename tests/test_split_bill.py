from collections.abc import Callable
from itertools import product

import pytest
from hypothesis import find, given
from hypothesis import strategies as st

from vericoding.split_bill.correct import split_bill
from vericoding.split_bill.faulty import drop_remainder, one_pays_all, remainder_from_last
from vericoding.split_bill.properties import (
    adds_up_to_total,
    differs_by_at_most_one_yen,
    earlier_never_pays_less,
    has_one_share_per_person,
)

Split = Callable[[int, int], list[int]]
Property = Callable[[int, int, list[int]], bool]

PROPERTIES: list[Property] = [
    has_one_share_per_person,
    adds_up_to_total,
    differs_by_at_most_one_yen,
    earlier_never_pays_less,
]

# 割り切れない、割り切れる、0 円、人数より少ない金額、1 人。
FIXED_BILLS = [(100, 3), (99, 3), (0, 3), (2, 5), (100, 1)]
GENERATED_BILLS = st.tuples(
    st.integers(min_value=0, max_value=1_000_000), st.integers(min_value=1, max_value=50)
)

each_fault = pytest.mark.parametrize(
    ("fault", "broken_property"),
    [
        (drop_remainder, adds_up_to_total),
        (one_pays_all, differs_by_at_most_one_yen),
        (remainder_from_last, earlier_never_pays_less),
    ],
)


def broken_properties(split: Split, total: int, people: int) -> list[Property]:
    shares = split(total, people)
    return [holds for holds in PROPERTIES if not holds(total, people, shares)]


@pytest.mark.parametrize(("total", "people"), FIXED_BILLS)
def test_correct_version_holds_on_fixed_examples(total: int, people: int) -> None:
    assert broken_properties(split_bill, total, people) == []


@given(bill=GENERATED_BILLS)
def test_correct_version_holds_on_generated_examples(bill: tuple[int, int]) -> None:
    assert broken_properties(split_bill, *bill) == []


@pytest.mark.parametrize(
    ("split", "shares"),
    [
        (split_bill, [34, 33, 33]),
        (drop_remainder, [33, 33, 33]),
        (one_pays_all, [100, 0, 0]),
        (remainder_from_last, [33, 33, 34]),
    ],
)
def test_each_version_splits_100_yen_as_planned(split: Split, shares: list[int]) -> None:
    assert split(100, 3) == shares


@each_fault
def test_fixed_example_finds_the_fault(fault: Split, broken_property: Property) -> None:
    assert broken_properties(fault, 100, 3) == [broken_property]


@each_fault
def test_generated_examples_find_the_fault(fault: Split, broken_property: Property) -> None:
    # 見つからなければ、find が NoSuchExample を投げて落ちる。
    find(GENERATED_BILLS, lambda bill: broken_properties(fault, *bill) == [broken_property])


@each_fault
@given(bill=GENERATED_BILLS)
def test_fault_breaks_no_other_property(
    fault: Split, broken_property: Property, bill: tuple[int, int]
) -> None:
    assert broken_properties(fault, *bill) in ([], [broken_property])


def test_properties_together_accept_only_the_correct_result() -> None:
    """小さな範囲の結果を全部並べ、4 つの性質を通るのが正しい版の結果だけだと見る。"""
    candidates = [
        list(shares) for size in range(5) for shares in product(range(-1, 6), repeat=size)
    ]
    for total, people in product(range(6), range(1, 4)):
        accepted = [
            shares
            for shares in candidates
            if all(holds(total, people, shares) for holds in PROPERTIES)
        ]
        assert accepted == [split_bill(total, people)]
