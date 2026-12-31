from vericoding.split_bill.compare import CHECKS, EXAMPLES
from vericoding.split_bill.correct import split_bill


def test_split_bill() -> None:
    for total, people in EXAMPLES:
        shares = split_bill(total, people)
        for _, holds in CHECKS[:2]:
            assert holds(total, people, shares)
