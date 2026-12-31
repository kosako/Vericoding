"""枚数と配り方の約束。いずれも結果が約束を守っていれば True を返す。"""


def conserves_cards(total: int, bank: int, hands: list[int]) -> bool:
    return bank + sum(hands) == total


def nonnegative(bank: int, hands: list[int]) -> bool:
    return bank >= 0 and all(hand >= 0 for hand in hands)


def follows_rule(bank: int, due: list[int], got: list[int]) -> bool:
    """配る前の残りと予定から、各自が受け取った枚数を検査する。"""
    if len(got) != len(due):
        return False
    if sum(due) <= bank:
        return got == due
    if due.count(0) == len(due) - 1:
        return all(
            received == (bank if amount else 0) for amount, received in zip(due, got, strict=True)
        )
    return not any(got)
