"""最後のカードを取る 3 つの設計について、Quint の答えを実測と照合する。"""

import re
import subprocess
import sys
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from itertools import pairwise, takewhile
from pathlib import Path
from typing import Literal

from vericoding import containers

SOURCE = Path(__file__).resolve().parents[2] / "quint" / "last_card"
IMAGE = "vericoding-quint:0.35.1"
STOCK = "stock_is_not_negative"
TOTAL = "cards_add_up"

type Design = Literal["look_then_take", "write_back", "take_at_once"]
type Method = Literal["run", "apalache", "tlc"]


@dataclass(frozen=True)
class Case:
    design: Design
    cards: int
    method: Method
    violation: str | None
    steps: int | None = None
    states: int | None = None
    limit: int | None = None

    @property
    def module(self) -> str:
        return f"{self.design}_{self.cards}"

    @property
    def label(self) -> str:
        method = {"run": "乱数", "apalache": "Apalache", "tlc": "TLC"}[self.method]
        limit = "" if self.limit is None else f"、{self.limit} 手まで"
        return f"{self.module}（{method}{limit}）"

    def command(self) -> list[str]:
        args = [f"/work/{self.design}.qnt", "--main", self.module, "--invariants", STOCK, TOTAL]
        if self.method != "run":
            return ["verify", *args, "--backend", self.method]
        args.extend(["--backend", "rust", "--seed", "1", "--max-samples", "10000"])
        if self.limit is not None:
            args.extend(["--max-steps", str(self.limit)])
        return ["run", *args]


EXPECTED = [
    Case("look_then_take", 1, "run", STOCK),
    Case("look_then_take", 1, "apalache", STOCK, steps=4),
    Case("look_then_take", 1, "tlc", STOCK, steps=4),
    Case("look_then_take", 19, "run", None),
    Case("look_then_take", 19, "apalache", None),
    Case("look_then_take", 19, "tlc", STOCK, steps=40),
    Case("look_then_take", 19, "run", None, limit=39),
    Case("look_then_take", 19, "run", STOCK, limit=40),
    Case("write_back", 1, "run", TOTAL),
    Case("write_back", 1, "apalache", TOTAL, steps=4),
    Case("write_back", 1, "tlc", TOTAL, steps=4),
    Case("write_back", 19, "run", TOTAL),
    Case("write_back", 19, "apalache", TOTAL, steps=4),
    Case("write_back", 19, "tlc", TOTAL, steps=4),
    Case("take_at_once", 1, "run", None),
    Case("take_at_once", 1, "apalache", None),
    Case("take_at_once", 1, "tlc", None, states=3),
    Case("take_at_once", 19, "run", None),
    Case("take_at_once", 19, "apalache", None),
    Case("take_at_once", 19, "tlc", None, states=210),
]


@dataclass(frozen=True)
class State:
    stock: int
    hands: dict[str, int]
    seen: dict[str, int]

    def successors(self, design: Design) -> Iterator["State"]:
        for person, cards in self.hands.items():
            hands = self.hands | {person: cards + 1}
            if design == "take_at_once":
                if self.stock > 0:
                    yield State(self.stock - 1, hands, {})
            elif self.seen[person] > 0:
                stock = self.seen[person] if design == "write_back" else self.stock
                yield State(stock - 1, hands, self.seen | {person: 0})
            elif self.stock > 0:
                yield State(self.stock, self.hands, self.seen | {person: self.stock})
        # rest は山が空で、取る途中の人もいないときだけ選べる。
        if self.stock <= 0 and not any(self.seen.values()):
            yield self

    def broken(self, cards: int) -> set[str]:
        broken = set()
        if self.stock < 0:
            broken.add(STOCK)
        if self.stock + sum(self.hands.values()) != cards:
            broken.add(TOTAL)
        return broken


def read_state(case: Case, index: int, block: str) -> State:
    header, _, body = block.partition("\n")
    if case.method == "tlc":
        # TLC は初期状態を State 1 と数え、変数の表示順も一定ではない。
        if not re.fullmatch(rf"State {index + 1}: <.+>", header):
            raise ValueError("TLC の場面の番号が違います。")
        prefix = rf"/\ {case.module}_{case.design}_"
        entries = body.splitlines()
        separator = " = "
        pair = r"\[akira \|-> (\d+), izumi \|-> (\d+)\]"
    else:
        if header != f"[State {index}]" or not body.startswith("{\n") or not body.endswith("\n}"):
            raise ValueError("場面の番号か書式が違います。")
        prefix = f"  {case.module}::{case.design}::"
        entries = body[2:-2].split(",\n")
        separator = ": "
        pair = r'Map\("akira" -> (\d+), "izumi" -> (\d+)\)'

    fields = {}
    for entry in entries:
        key, _, value = entry.partition(separator)
        if not key.startswith(prefix) or key in fields:
            raise ValueError("変数の名前が違うか、重複しています。")
        fields[key] = value
    maps = ["hands"] if case.design == "take_at_once" else ["hands", "seen"]
    if fields.keys() != {prefix + key for key in ["stock", *maps]}:
        raise ValueError("場面の変数が設計と一致しません。")
    values = {}
    for key in maps:
        match = re.fullmatch(pair, fields[prefix + key])
        if not match:
            raise ValueError("2 人の枚数を読めません。")
        values[key] = {"akira": int(match[1]), "izumi": int(match[2])}
    stock = fields[prefix + "stock"]
    if not re.fullmatch(r"-?\d+", stock):
        raise ValueError("山の枚数を読めません。")
    seen = {} if case.design == "take_at_once" else values["seen"]
    return State(int(stock), values["hands"], seen)


def check_trace(case: Case, output: str) -> int:
    marker = "State " if case.method == "tlc" else "[State "
    lines = iter(output.splitlines())
    trace: list[State] = []
    for line in lines:
        if line.startswith(marker):
            block = "\n".join([line, *takewhile(bool, lines)])
            trace.append(read_state(case, len(trace), block))
    if not trace:
        raise ValueError("手順を読み取れません。")
    empty = {"akira": 0, "izumi": 0}
    if trace[0] != State(case.cards, empty, {} if case.design == "take_at_once" else empty):
        raise ValueError("最初の枚数が違います。")
    for step, (before, after) in enumerate(pairwise(trace), 1):
        if before.broken(case.cards):
            raise ValueError(f"{step} 手目の前に約束が破れています。")
        if after not in before.successors(case.design):
            raise ValueError(f"{step} 手目が設計にありません。")
    broken = trace[-1].broken(case.cards)
    expected = {case.violation} if case.violation else set()
    if broken != expected:
        actual = "、".join(sorted(broken)) or "なし"
        raise ValueError(f"最後に破れた約束は {actual}、期待は {case.violation or 'なし'} です。")
    steps = len(trace) - 1
    if case.method != "run" and steps != case.steps:
        raise ValueError(f"{steps} 手でした。期待は {case.steps} 手です。")
    return steps


def check_completion(case: Case, output: str) -> str:
    if case.method == "run":
        checked = re.findall(r"^Checked invariants: (.*)$", output, re.MULTILINE)
        if checked != [f"{STOCK}, {TOTAL}"]:
            raise ValueError("調べた約束が違います。")
        counts = re.findall(
            r"^all_cards_taken was observed in (\d+) trace\(s\) out of (\d+) explored ",
            output,
            re.MULTILINE,
        )
        if len(counts) != 1 or counts[0][1] != "10000" or int(counts[0][0]) > 10000:
            raise ValueError("10,000 回の結果を読めません。")
        taken = int(counts[0][0])
        if case.design == "take_at_once" and taken != 10000:
            raise ValueError("最後の 1 枚まで取れなかった回があります。")
        steps = check_trace(case, output)
        limit = 20 if case.limit is None else case.limit
        if steps != limit:
            raise ValueError(f"{steps} 手でした。期待は {limit} 手です。")
        return f"10,000 回中 {taken:,} 回で山が空になりました"
    if case.method == "apalache":
        if not (
            re.search(r"^State 0: Checking 2 state invariants\b", output, re.MULTILINE)
            and re.search(r"^Step 10: picking a transition\b", output, re.MULTILINE)
            and re.search(r"^The outcome is: NoError\b", output, re.MULTILINE)
        ):
            raise ValueError("2 つの約束を 10 手まで調べた記録がありません。")
        return "10 手まで調べました"
    counts = re.findall(
        r"^\d+ states generated, (\d+) distinct states found, 0 states left on queue\.$",
        output,
        re.MULTILINE,
    )
    if (
        "Model checking completed. No error has been found." not in output.splitlines()
        or counts != [str(case.states)]
    ):
        raise ValueError(f"TLC が {case.states} 場面を調べ終えた記録がありません。")
    return f"{case.states} 場面すべてを調べました"


def measure(case: Case, returncode: int, output: str) -> str:
    output = re.sub(r"\x1b\[[0-9;]*m", "", output)
    if "Downloading" in output or "Fetching" in output:
        raise ValueError("実行中に部品を取得しようとしました。")
    reports = re.findall(r"^\[(?:violation|ok|warning)\].*$", output, re.MULTILINE)
    if len(reports) != 1:
        raise ValueError("Quint の答えを特定できません。")
    # 終了コード 1 は、反例のほかに構文エラーや次の手がない場合にも返る。
    errors = re.findall(r"^error: (.*)$", output, re.MULTILINE)
    counterexample = "Invariant violated" if case.method == "run" else "found a counterexample"
    if errors and (case.violation is None or errors != [counterexample]):
        raise ValueError(f"Quint がエラーを報告しました。{errors[0]}")
    summary, _, timing = reports[0].partition(" (")
    if not timing.endswith(")."):
        raise ValueError("Quint の結果が途中で切れているか、書式が違います。")
    names = re.findall(r"^ *❌ (.*)$", output, re.MULTILINE)
    if case.violation is None:
        ok = summary == "[ok] No violation found"
        warning = case.method == "run" and (
            summary == "[warning] No violation found, but no trace reached all_cards_taken"
        )
        if returncode != 0 or not (ok or warning) or names:
            raise ValueError("期待は「見つからなかった」です。")
        return f"見つからなかった。{check_completion(case, output)}"

    if returncode != 1 or summary != "[violation] Found an issue":
        raise ValueError(f"{case.violation} を破る手順が報告されていません。")
    if case.method == "tlc":
        if "Error: Invariant q_inv is violated." not in output.splitlines():
            raise ValueError("TLC が約束の違反を報告していません。")
    elif names != [case.violation]:
        raise ValueError(f"報告された約束が違います。期待は {case.violation}")
    steps = check_trace(case, output)
    return f"{case.violation} を破る手順が見つかった（{steps} 手）"


def verify(case: Case) -> tuple[bool, str]:
    completed = containers.run(IMAGE, SOURCE, *case.command(), offline=True)
    if isinstance(completed, str):
        return False, f"測定の失敗。{completed}"
    try:
        return True, measure(case, completed.returncode, completed.stdout)
    except ValueError as exc:
        return (
            False,
            f"測定の失敗。{exc} 終了コード {completed.returncode}\n{completed.stdout.strip()}",
        )


def main() -> int:
    error = containers.setup_error(IMAGE, "quint")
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
                ok, detail = False, f"測定の失敗。{exc}"
            if ok:
                print(f"OK {case.label} {detail}")
            else:
                failed = True
                print(f"NG {case.label} {detail}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
