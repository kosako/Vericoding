import random

import pytest

from vericoding.hidden_points import compare


def test_comparison(capsys: pytest.CaptureFixture[str]) -> None:
    state = random.getstate()
    assert compare.main() == 0
    assert random.getstate() == state
    lines = capsys.readouterr().out.splitlines()
    rows = [line.split(" | ") for line in lines if "|" in line][1:]
    assert len(rows) == 9
    assert [i for i, row in enumerate(rows) if int(row[2])] == [1, 2, 3, 4, 5]
    assert [i for i, row in enumerate(rows) if int(row[5])] == [3, 5, 6, 8]
    assert int(rows[0][6]) > 0
    assert int(rows[7][6]) > 0
    assert int(rows[7][4]) == 3 * int(rows[0][4])
    assert rows[5][4:] == rows[6][4:]
    assert sum("の食い違い。" in line for line in lines) == 5
    assert sum("の言いすぎ。" in line for line in lines) == 4
