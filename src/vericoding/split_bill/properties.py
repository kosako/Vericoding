"""割り勘の結果が守る 4 つの性質。

正しい金額を計算し直さず、結果だけを見て判定する。どれも、成り立てば True を返す。
"""

from itertools import pairwise


def has_one_share_per_person(total: int, people: int, shares: list[int]) -> bool:
    """要素の数が、人数と同じである。"""
    return len(shares) == people


def adds_up_to_total(total: int, people: int, shares: list[int]) -> bool:
    """全員の支払いを足すと、合計の金額に一致する。"""
    return sum(shares) == total


def differs_by_at_most_one_yen(total: int, people: int, shares: list[int]) -> bool:
    """支払いの差は、最大でも 1 円である。"""
    return max(shares, default=0) - min(shares, default=0) <= 1


def earlier_never_pays_less(total: int, people: int, shares: list[int]) -> bool:
    """並び順で前の人の支払いは、後ろの人より少なくならない。

    ほかの 3 つと合わせると「余りは先頭から 1 円ずつ持つ」と同じ意味になる。
    """
    return all(earlier >= later for earlier, later in pairwise(shares))
