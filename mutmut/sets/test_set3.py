from vericoding.split_bill.compare import CHECKS, random_bills
from vericoding.split_bill.correct import split_bill


def test_split_bill() -> None:
    for total, people in random_bills(size=100, max_people=10, seed=0):
        shares = split_bill(total, people)
        for _, holds in CHECKS:
            assert holds(total, people, shares)
