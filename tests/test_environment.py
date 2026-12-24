import sys
from pathlib import Path

import vericoding

ROOT = Path(__file__).resolve().parents[1]


def test_runs_on_the_pinned_python() -> None:
    """実験の結果を比べられるように、.python-version と同じ版で動いていることを見る。"""
    pinned = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    assert f"{sys.version_info.major}.{sys.version_info.minor}" == pinned


def test_uses_the_package_in_this_repository() -> None:
    """別の場所に入った同じ名前の package を試していないことを見る。"""
    assert vericoding.__file__ is not None
    assert Path(vericoding.__file__).resolve().is_relative_to(ROOT / "src")
