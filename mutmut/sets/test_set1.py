from vericoding.split_bill.compare import CHECKS
from vericoding.split_bill.correct import split_bill


def test_split_bill() -> None:
    shares = split_bill(99, 3)
    for _, holds in CHECKS:
        assert holds(99, 3, shares)
