import runpy
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from vericoding.split_bill import compare, correct, properties

SETS = Path(__file__).resolve().parents[1] / "mutmut" / "sets"
EXAMPLES = [(100, 3), (99, 3), (101, 3), (2, 5), (1000, 4)]


@pytest.mark.parametrize(
    ("number", "bills", "count"),
    [
        (1, [(99, 3)], 4),
        (2, EXAMPLES, 4),
        (3, list(compare.random_bills(size=100, max_people=10, seed=0)), 4),
        (5, EXAMPLES, 2),
    ],
)
def test_inputs_and_properties(
    monkeypatch: pytest.MonkeyPatch, number: int, bills: list[tuple[int, int]], count: int
) -> None:
    # 元の関数を実行し、入力ごとにどの約束で答えを調べたかも記録する。
    split = Mock(wraps=correct.split_bill)
    expected = [call(t, p, correct.split_bill(t, p)) for t, p in bills]
    checks = {holds: Mock(wraps=holds) for _, holds in compare.CHECKS}
    monkeypatch.setattr(correct, "split_bill", split)
    monkeypatch.setattr(compare, "CHECKS", [(name, checks[f]) for name, f in compare.CHECKS])
    test = runpy.run_path(str(SETS / f"test_set{number}.py"))["test_split_bill"]
    test()
    assert split.call_args_list == [call(t, p) for t, p in bills]
    for i, holds in enumerate(
        [
            properties.has_one_share_per_person,
            properties.adds_up_to_total,
            properties.differs_by_at_most_one_yen,
            properties.earlier_never_pays_less,
        ]
    ):
        assert checks[holds].call_args_list == (expected if i < count else [])
        if i < count:
            checks[holds].return_value = False
            with pytest.raises(AssertionError):
                test()
            checks[holds].return_value = True
