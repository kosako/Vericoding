"""銀行から実際に渡す枚数を、人ごとに返す。"""


def deal(bank: int, due: list[int]) -> list[int]:
    if sum(due) <= bank:
        return due.copy()
    got = [0] * len(due)
    recipients = [i for i, amount in enumerate(due) if amount > 0]
    if len(recipients) == 1:
        got[recipients[0]] = bank
    return got
