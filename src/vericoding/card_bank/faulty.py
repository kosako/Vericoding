"""足りないときの配り方をわざと誤らせた版。"""


def over_bank(bank: int, due: list[int]) -> list[int]:
    """足りなくても予定どおり渡す。"""
    return due.copy()


def first_come(bank: int, due: list[int]) -> list[int]:
    """銀行の残りが尽きるまで、先頭の人から順に渡す。"""
    got = []
    for amount in due:
        given = min(amount, bank)
        got.append(given)
        bank -= given
    return got


def no_exception(bank: int, due: list[int]) -> list[int]:
    """もらうはずの人が 1 人だけでも、足りなければ渡さない。"""
    return due.copy() if sum(due) <= bank else [0] * len(due)
