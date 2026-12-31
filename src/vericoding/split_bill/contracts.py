"""割り勘の 6 つの版と、人数を 1〜30 人に限った 3 つの版を CrossHair で調べる。"""

from vericoding.split_bill import correct, faulty
from vericoding.split_bill.properties import (  # noqa: F401
    adds_up_to_total,
    differs_by_at_most_one_yen,
    earlier_never_pays_less,
    has_one_share_per_person,
)


def check_split_bill(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: people >= 1
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return correct.split_bill(total, people)


def check_drop_remainder(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: people >= 1
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return faulty.drop_remainder(total, people)


def check_one_pays_all(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: people >= 1
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return faulty.one_pays_all(total, people)


def check_remainder_from_last(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: people >= 1
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return faulty.remainder_from_last(total, people)


def check_capped_at_20(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: people >= 1
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return faulty.capped_at_20(total, people)


def check_capped_at_50(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: people >= 1
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return faulty.capped_at_50(total, people)


def check_split_bill_up_to_30(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: 1 <= people <= 30
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return correct.split_bill(total, people)


def check_capped_at_20_up_to_30(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: 1 <= people <= 30
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return faulty.capped_at_20(total, people)


def check_capped_at_50_up_to_30(total: int, people: int) -> list[int]:
    """
    pre: total >= 0
    pre: 1 <= people <= 30
    post: has_one_share_per_person(total, people, __return__)
    post: adds_up_to_total(total, people, __return__)
    post: differs_by_at_most_one_yen(total, people, __return__)
    post: earlier_never_pays_less(total, people, __return__)
    """
    return faulty.capped_at_50(total, people)
