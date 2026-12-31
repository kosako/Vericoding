"""割り勘の 7 組について、TanStack Oracles の区分と断った約束を実測と照合する。"""

import json
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from vericoding import containers

SOURCE = Path(__file__).resolve().parents[2] / "oracles" / "split_bill"
IMAGE = "vericoding-oracles:0.0.11"
SETS = (1, 2, 3, 5, 6, 7, 8)

# 別の組が断った書き換えも killed になるため、調べる組だけを複製する。
RUN = """
work=$(mktemp -d)
cp -R src mutants package.json tsconfig.json vitest.config.ts "$work"
mkdir "$work/tests"
cp tests/shared.ts "$1" "$work/tests"
cd "$work"
ln -s /opt/oracles/node_modules node_modules
oracle-gaps --package . --source src/splitBill.ts --seed 0 --no-store \
    --mutants mutants --contexts 2 --out "$work/out" >run.log 2>&1 || {
    code=$?
    cat run.log
    exit "$code"
}
cat out/results.json
"""


@dataclass(frozen=True)
class Answer:
    status: str
    law: str | None = None

    def __str__(self) -> str:
        return self.status if self.law is None else f"{self.status}（{self.law}）"


TOTAL = Answer("killed", "足すと合計")
GAP = Answer("killed", "差は最大 1 円")
ORDER = Answer("killed", "前の人は後ろの人より少なく払わない")
MODEL = Answer("killed", "手本と同じ")
RETURNS = Answer("killed", "例外を投げずに並びを返す")
CRASH = Answer("crashed")
UNJUDGED = Answer("not-judged")
UNSEEN = Answer("not-observed")

# 列は SETS の順。組 1 の M4 は記録が変わらないが、0.0.11 の報告どおりにする。
EXPECTED = {
    "splitBill.ts:M1": (TOTAL, TOTAL, TOTAL, TOTAL, TOTAL, MODEL, TOTAL),
    "splitBill.ts:M2": (CRASH, CRASH, CRASH, CRASH, CRASH, MODEL, RETURNS),
    "splitBill.ts:M3": (CRASH, CRASH, CRASH, CRASH, CRASH, CRASH, RETURNS),
    "splitBill.ts:M4": (UNJUDGED, TOTAL, TOTAL, TOTAL, TOTAL, MODEL, TOTAL),
    "splitBill.ts:M5": (CRASH, CRASH, CRASH, CRASH, CRASH, CRASH, RETURNS),
    "authored:drop-remainder": (UNSEEN, TOTAL, TOTAL, TOTAL, TOTAL, MODEL, TOTAL),
    "authored:one-pays-all": (GAP, GAP, GAP, UNJUDGED, UNSEEN, MODEL, GAP),
    "authored:remainder-from-last": (UNSEEN, ORDER, ORDER, UNJUDGED, UNSEEN, MODEL, ORDER),
    "authored:capped-at-20": (UNSEEN,) * 7,
    "authored:capped-at-50": (UNSEEN,) * 7,
    "authored:same-remainder": (UNSEEN,) * 7,
}

FIRST = "new Array<number>(remainder).fill(base + 1)"
LAST = "new Array<number>(people - remainder).fill(base)"
SHARES = f"[\n    ...{FIRST},\n    ...{LAST},\n  ]"
type Change = tuple[int, str, str, str]
AUTOMATIC: dict[str, Change] = {
    "splitBill.ts:M1": (4, "value-undefined", "Math.floor(total / people)", "undefined"),
    "splitBill.ts:M2": (6, "return-undefined", SHARES, "undefined"),
    "splitBill.ts:M3": (7, "value-undefined", FIRST, "undefined"),
    "splitBill.ts:M4": (7, "arithmetic-swap", "+", "-"),
    "splitBill.ts:M5": (8, "value-undefined", LAST, "undefined"),
}


def changes() -> dict[str, Change]:
    source = (SOURCE / "src/splitBill.ts").read_text(encoding="utf-8")
    chosen = json.loads((SOURCE / "mutants/chosen.json").read_text(encoding="utf-8"))
    if not isinstance(chosen, list) or len(chosen) != 6:
        raise ValueError("chosen.json の書き換えが 6 通りではありません。")
    result = AUTOMATIC.copy()
    for item in chosen:
        match item:
            case {"id": str(name), "find": str(before), "replace": str(after)}:
                if source.count(before) != 1:
                    raise ValueError(f"{name} の書き換え箇所を特定できません。")
                line = source.count("\n", 0, source.index(before)) + 1
                result[f"authored:{name}"] = (line, "authored", before, after)
            case _:
                raise ValueError("chosen.json の書き換えを読めません。")
    if result.keys() != EXPECTED.keys():
        raise ValueError("書き換えの一覧が実測と一致しません。")
    return result


def read_answer(row: dict[str, object]) -> Answer:
    match row.get("outcome"), row.get("class"), row.get("laws"):
        case "killed", None, [str(law)]:
            return Answer("killed", law)
        case "crashed", None, None:
            return Answer("crashed")
        case "survived", ("not-judged" | "not-observed") as reason, None:
            return Answer(reason)
        case _:
            raise ValueError(f"{row['id']} の区分か約束を読めません。")


def measure(group: int, returncode: int, output: str) -> str:
    if returncode:
        raise ValueError(f"終了コード {returncode}\n{output.strip()}")
    try:
        data = json.loads(output)
    except json.JSONDecodeError as exc:
        raise ValueError("results.json を読めません。") from exc
    if not isinstance(data, dict) or data.get("provisional") is not False:
        raise ValueError("確定した結果がありません。")
    if data.get("nondeterministic") != []:
        raise ValueError("元のコードで記録が一致したことを確認できません。")
    baseline = data.get("baseline")
    if not isinstance(baseline, list) or len(baseline) != 1 or not isinstance(baseline[0], dict):
        raise ValueError("元のコードで調べたファイルが 1 つではありません。")
    test = baseline[0]
    if (
        test.get("file") != f"tests/set{group}.oracle.test.ts"
        or any(type(test.get(key)) is not int for key in ("passed", "failed", "skipped"))
        or test["passed"] <= 0
        or test["failed"] != 0
        or test["skipped"] != 0
    ):
        raise ValueError("元のコードで対象のテストがすべて通った記録がありません。")

    rows = data.get("results")
    if not isinstance(rows, list) or len(rows) != 11:
        raise ValueError("書き換えが 11 通りではありません。")
    remaining = changes()
    counts: Counter[str] = Counter()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(name := row.get("id"), str):
            raise ValueError("書き換えの名前を読めません。")
        if name not in remaining:
            raise ValueError(f"書き換えが重複しているか、一覧にありません。{name}")
        change = (row.get("line"), row.get("operator"), row.get("original"), row.get("replacement"))
        if change != remaining.pop(name):
            raise ValueError(f"書き換えの中身が違います。{name}")
        actual = read_answer(row)
        expected = EXPECTED[name][SETS.index(group)]
        if actual != expected:
            raise ValueError(f"{name} は {actual}、期待は {expected} です。")
        counts[actual.status] += 1
    labels = ("killed", "not-judged", "not-observed", "crashed")
    return "、".join(f"{label} {counts[label]} 通り" for label in labels)


def verify(group: int) -> str:
    test = f"tests/set{group}.oracle.test.ts"
    completed = containers.run(IMAGE, SOURCE, "sh", "-ec", RUN, "sh", test, offline=True)
    if isinstance(completed, str):
        raise ValueError(completed)
    return measure(group, completed.returncode, completed.stdout)


def main() -> int:
    error = containers.setup_error(IMAGE, "oracles")
    if error:
        print(error, file=sys.stderr)
        return 1

    failed = False
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [(group, pool.submit(verify, group)) for group in SETS]
        for group, job in jobs:
            try:
                print(f"OK Oracles 組 {group} {job.result()}")
            except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
                print(f"NG Oracles 組 {group} {exc}", file=sys.stderr)
                failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
