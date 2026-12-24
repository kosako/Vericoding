"""正しい版。余りは、並び順の先頭から 1 円ずつ持つ。"""


def split_bill(total: int, people: int) -> list[int]:
    base, remainder = divmod(total, people)
    return [base + 1] * remainder + [base] * (people - remainder)
