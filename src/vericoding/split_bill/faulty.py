"""わざと誤らせた版。検査が誤りを見つけるかを調べるために使う。"""


def drop_remainder(total: int, people: int) -> list[int]:
    """余りを切り捨てたままにする。"""
    return [total // people] * people


def one_pays_all(total: int, people: int) -> list[int]:
    """先頭の 1 人が全額を払う。"""
    return [total] + [0] * (people - 1)


def remainder_from_last(total: int, people: int) -> list[int]:
    """余りを、並び順の末尾から 1 円ずつ持つ。"""
    base, remainder = divmod(total, people)
    return [base] * (people - remainder) + [base + 1] * remainder
