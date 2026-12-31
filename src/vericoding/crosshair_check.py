"""割り勘の四つの約束について、CrossHair の答えを実測と照合する。"""

import inspect
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from vericoding import containers
from vericoding.split_bill import contracts
from vericoding.split_bill.compare import CHECKS, Split

SOURCE = Path(__file__).resolve().parents[1]
IMAGE = "vericoding-crosshair:0.0.119"
REPORT_PATH = "/work/vericoding/split_bill/contracts.py"


class Answer(StrEnum):
    FOUND = "入力が見つかった"
    CONFIRMED = "すべての場合を調べた"
    UNKNOWN = "見つからなかった"
    FAILED = "測定の失敗"


@dataclass(frozen=True)
class Case:
    function: Split
    seconds: int | None
    expected: tuple[Answer, ...]
    up_to_30: bool = False

    @property
    def label(self) -> str:
        time = "既定" if self.seconds is None else f"約束ごとに {self.seconds} 秒"
        people = "1〜30 人" if self.up_to_30 else "1 人以上"
        return f"{self.function.__name__}（{people}、{time}）"


UNKNOWN = (Answer.UNKNOWN,) * 4
CONFIRMED = (Answer.CONFIRMED,) * 4
DROP = (Answer.UNKNOWN, Answer.FOUND, Answer.UNKNOWN, Answer.UNKNOWN)
ONE_PAYS = (Answer.UNKNOWN, Answer.UNKNOWN, Answer.FOUND, Answer.UNKNOWN)
FROM_LAST = (Answer.UNKNOWN, Answer.UNKNOWN, Answer.UNKNOWN, Answer.FOUND)
CAPPED = (Answer.FOUND, Answer.FOUND, Answer.UNKNOWN, Answer.UNKNOWN)
EXPECTED = [
    Case(contracts.check_split_bill, None, UNKNOWN),
    Case(contracts.check_split_bill, 10, UNKNOWN),
    Case(contracts.check_drop_remainder, None, DROP),
    Case(contracts.check_drop_remainder, 10, DROP),
    Case(contracts.check_one_pays_all, None, ONE_PAYS),
    Case(contracts.check_one_pays_all, 10, ONE_PAYS),
    Case(contracts.check_remainder_from_last, None, FROM_LAST),
    Case(contracts.check_remainder_from_last, 10, FROM_LAST),
    Case(contracts.check_capped_at_20, None, UNKNOWN),
    Case(contracts.check_capped_at_20, 10, CAPPED),
    Case(contracts.check_capped_at_50, None, UNKNOWN),
    Case(contracts.check_capped_at_50, 10, CAPPED),
    Case(contracts.check_split_bill_up_to_30, 10, CONFIRMED, up_to_30=True),
    Case(
        contracts.check_capped_at_20_up_to_30,
        10,
        (Answer.FOUND, Answer.FOUND, Answer.CONFIRMED, Answer.CONFIRMED),
        up_to_30=True,
    ),
    Case(contracts.check_capped_at_50_up_to_30, 10, CONFIRMED, up_to_30=True),
]


@dataclass(frozen=True)
class Result:
    answer: Answer
    example: tuple[int, int] | None = None

    def __str__(self) -> str:
        if self.example is None:
            return self.answer
        total, people = self.example
        return f"{self.answer}（{total} 円を {people} 人）"


def post_lines(case: Case) -> list[int]:
    source, first = inspect.getsourcelines(case.function)
    pre = [line.strip() for line in source if line.strip().startswith("pre:")]
    posts = {
        number: line.strip()
        for number, line in enumerate(source, first)
        if line.strip().startswith("post:")
    }
    people = "1 <= people <= 30" if case.up_to_30 else "people >= 1"
    if pre != ["pre: total >= 0", f"pre: {people}"]:
        raise ValueError(f"入力の条件が違います。{case.label}")
    if list(posts.values()) != [
        f"post: {holds.__name__}(total, people, __return__)" for _, holds in CHECKS
    ]:
        raise ValueError(f"約束の内容か順番が違います。{case.label}")
    return list(posts)


def read_answer(case: Case, index: int, message: str) -> Result:
    if message == "info: Confirmed over all paths.":
        return Result(Answer.CONFIRMED)
    if message == "info: Not confirmed.":
        return Result(Answer.UNKNOWN)

    match = re.fullmatch(
        rf"error: false when calling {re.escape(case.function.__name__)}"
        r"\(([0-9]+), ([0-9]+)\) \(which returns (\[.*\])\)",
        message,
    )
    if not match:
        return Result(Answer.FAILED)
    try:
        total, people = int(match[1]), int(match[2])
    except ValueError:
        return Result(Answer.FAILED)
    if people < 1 or (case.up_to_30 and people > 30):
        return Result(Answer.FAILED)
    # 再計算はコンテナの外で行う。異常な報告で巨大なリストを作らない。
    if people > 1_000_000:
        return Result(Answer.FAILED)
    shares = case.function(total, people)
    _, holds = CHECKS[index]
    reported = match[3][1:-1].split(", ")
    if holds(total, people, shares) or len(shares) != len(reported):
        return Result(Answer.FAILED)
    if any(str(share) != value for share, value in zip(shares, reported, strict=True)):
        return Result(Answer.FAILED)
    return Result(Answer.FOUND, (total, people))


def measure(case: Case, returncode: int, output: str) -> list[Result]:
    # 表示順は使わず、この関数の post の行に一つずつ答えがあることを求める。
    numbers = post_lines(case)
    messages: dict[str, str] = {}
    for line in output.splitlines():
        location, _, message = line.partition(": ")
        if location in messages:
            raise ValueError(f"同じ行に複数の答えがあります。{location}")
        messages[location] = message
    locations = [f"{REPORT_PATH}:{number}" for number in numbers]
    if messages.keys() != set(locations):
        raise ValueError("報告された行が四つの約束と一致しません。")
    results = [read_answer(case, i, messages[loc]) for i, loc in enumerate(locations)]
    answers = {result.answer for result in results}
    if Answer.FAILED not in answers and returncode != int(Answer.FOUND in answers):
        raise ValueError("終了コードが答えと一致しません。")
    return results


def verify(case: Case) -> tuple[bool, str]:
    args = () if case.seconds is None else ("--per_condition_timeout", str(case.seconds))
    completed = containers.run(
        IMAGE,
        SOURCE,
        "check",
        "--report_all",
        *args,
        f"{contracts.__name__}.{case.function.__name__}",
        env=("PYTHONPATH=/work",),
    )
    if isinstance(completed, str):
        return False, f"{Answer.FAILED}。{completed}"
    code, output = completed.returncode, completed.stdout
    try:
        results = measure(case, code, output)
    except ValueError as exc:
        return False, f"{Answer.FAILED}。{exc} 終了コード {code}\n{output.strip()}"

    lines = []
    ok = True
    for (name, _), result, expected in zip(CHECKS, results, case.expected, strict=True):
        line = f"  {name}　{result}"
        if result.answer == Answer.FAILED or result.answer != expected:
            ok = False
            line += f"（期待は「{expected}」）"
        lines.append(line)
    if not ok:
        lines.append(f"終了コード {code}\n{output.strip()}")
    return ok, "\n" + "\n".join(lines)


def main() -> int:
    functions = {
        name
        for name, function in inspect.getmembers(contracts, inspect.isfunction)
        if function.__module__ == contracts.__name__
    }
    expected = {case.function.__name__ for case in EXPECTED}
    if functions != expected:
        for name in sorted(functions - expected):
            print(f"期待の一覧にありません。{name}", file=sys.stderr)
        for name in sorted(expected - functions):
            print(f"関数がありません。{name}", file=sys.stderr)
        return 1

    error = containers.setup_error(IMAGE, "crosshair")
    if error:
        print(error, file=sys.stderr)
        return 1

    failed = False
    with ThreadPoolExecutor(max_workers=containers.MAX_WORKERS) as pool:
        jobs = [(case, pool.submit(verify, case)) for case in EXPECTED]
        for case, job in jobs:
            try:
                ok, detail = job.result()
            except (OSError, subprocess.TimeoutExpired) as exc:
                ok, detail = False, f"{Answer.FAILED}。{exc}"
            if ok:
                print(f"OK {case.label}{detail}")
            else:
                failed = True
                print(f"NG {case.label} {detail}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
