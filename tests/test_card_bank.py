import pytest

from vericoding.card_bank import compare, properties
from vericoding.card_bank.correct import deal
from vericoding.card_bank.faulty import first_come, no_exception, over_bank


@pytest.mark.parametrize(
    ("distribute", "due", "expected", "nonnegative", "follows_rule"),
    [
        (deal, [2, 1, 0, 0], [2, 1, 0, 0], True, True),
        (over_bank, [2, 1, 0, 0], [2, 1, 0, 0], True, True),
        (first_come, [2, 1, 0, 0], [2, 1, 0, 0], True, True),
        (no_exception, [2, 1, 0, 0], [2, 1, 0, 0], True, True),
        (deal, [2, 2, 0, 0], [0, 0, 0, 0], True, True),
        (over_bank, [2, 2, 0, 0], [2, 2, 0, 0], False, False),
        (first_come, [2, 2, 0, 0], [2, 1, 0, 0], True, False),
        (no_exception, [2, 2, 0, 0], [0, 0, 0, 0], True, True),
        (deal, [4, 0, 0, 0], [3, 0, 0, 0], True, True),
        (over_bank, [4, 0, 0, 0], [4, 0, 0, 0], False, False),
        (first_come, [4, 0, 0, 0], [3, 0, 0, 0], True, True),
        (no_exception, [4, 0, 0, 0], [0, 0, 0, 0], True, False),
    ],
)
def test_three_cases_with_three_cards_in_bank(
    distribute: compare.Deal,
    due: list[int],
    expected: list[int],
    nonnegative: bool,
    follows_rule: bool,
) -> None:
    got = distribute(3, due)
    assert got == expected
    left = 3 - sum(got)
    assert properties.conserves_cards(3, left, got)
    assert properties.nonnegative(left, got) == nonnegative
    assert properties.follows_rule(3, due, got) == follows_rule


def test_only_the_intended_recipient_gets_the_remainder() -> None:
    due = [0, 0, 2, 0]
    assert deal(1, due) == [0, 0, 1, 0]
    assert properties.follows_rule(1, due, [0, 0, 1, 0])
    assert not properties.follows_rule(1, due, [1, 0, 0, 0])
    assert not properties.follows_rule(1, due, [1, 0, 1, 0])
    assert not properties.follows_rule(1, due, [0, 0, 1])
    assert deal(0, due) == [0, 0, 0, 0]
    assert properties.follows_rule(0, due, [0, 0, 0, 0])


def test_conservation_and_nonnegativity_are_independent() -> None:
    assert not properties.conserves_cards(19, 18, [0, 0, 0, 0])
    assert properties.nonnegative(18, [0, 0, 0, 0])
    assert properties.conserves_cards(19, 18, [2, -1, 0, 0])
    assert not properties.nonnegative(18, [2, -1, 0, 0])
