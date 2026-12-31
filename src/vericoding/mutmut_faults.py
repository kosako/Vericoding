"""1 組のテストを別プロセスで動かし、assert で気づいた場合だけを区別する。"""

import sys

import pytest

from vericoding.split_bill import correct, faulty

FAULTS = (
    faulty.drop_remainder,
    faulty.one_pays_all,
    faulty.remainder_from_last,
    faulty.capped_at_20,
    faulty.capped_at_50,
)


def select_version(name: str) -> None:
    # faulty は読み込み時に元の split_bill を保持する。テストの import は差し替え後。
    if name != "correct":
        correct.split_bill = next(f for f in FAULTS if f.__name__ == name)


class Verdict:
    def __init__(self) -> None:
        self.passed = 0
        self.assertions = 0
        self.errors = 0

    def pytest_runtest_makereport(self, item: pytest.Item, call: pytest.CallInfo[None]) -> None:
        if call.excinfo is None:
            if call.when == "call":
                self.passed += 1
        elif (
            call.when == "call"
            and call.excinfo.errisinstance(AssertionError)
            and call.excinfo.traceback[-1].path == item.path
        ):
            self.assertions += 1
        else:
            self.errors += 1


def main(version: str, paths: list[str]) -> int:
    select_version(version)
    verdict = Verdict()
    code = pytest.main(["-q", "-p", "no:cacheprovider", *paths], plugins=[verdict])
    if verdict.errors:
        return 1
    if code == pytest.ExitCode.OK and verdict.passed and not verdict.assertions:
        print("survived")
    elif code == pytest.ExitCode.TESTS_FAILED and verdict.assertions:
        print("killed")
    else:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
