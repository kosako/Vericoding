"""割り勘のテスト 5 組を、mutmut と人が選んだ誤りで調べる。"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from vericoding import containers
from vericoding.mutmut_expected import EXPECTED
from vericoding.split_bill import correct

ROOT = Path(__file__).resolve().parents[2]
IMAGE = "vericoding-mutmut:3.10.0"
SETS = {
    1: ("mutmut/sets/test_set1.py",),
    2: ("mutmut/sets/test_set2.py",),
    3: ("mutmut/sets/test_set3.py",),
    4: ("tests/test_split_bill.py", "tests/test_compare.py"),
    5: ("mutmut/sets/test_set5.py",),
}
# 誤りごとに見逃した組を並べる。
MISSED = {
    "drop_remainder": ("余りを切り捨てる", (1,)),
    "one_pays_all": ("1 人が全額を払う", (5,)),
    "remainder_from_last": ("余りを末尾から持つ", (1, 5)),
    "capped_at_20": ("20 人で打ち切る", (1, 2, 3, 5)),
    "capped_at_50": ("50 人で打ち切る", (1, 2, 3, 4, 5)),
}
LABEL = {
    "killed": "気づいた",
    "survived": "見逃した",
    "no tests": "書き換えた関数を呼ぶテストがない",
}
CONFIG = """[tool.mutmut]
source_paths = ["src/"]
only_mutate = ["src/vericoding/split_bill/correct.py", "src/vericoding/split_bill/properties.py"]
pytest_add_cli_args_test_selection = ["tests/"]
"""

# sh -e で run、results、show のどれが失敗してもコンテナを異常終了させる。
RUN = """
work=$(mktemp -d)
cp -R src tests pyproject.toml "$work"
cd "$work"
export PYTHONPATH="$PWD/src"
mutmut run >run.log 2>&1 || { cat run.log; exit 1; }
mutmut results --all true
for name do
    echo "@@show $name"
    mutmut show "$name"
done
"""


def prepare(work: Path, group: int) -> None:
    package = Path("src/vericoding")
    bill = package / "split_bill"
    (work / bill).mkdir(parents=True)
    shutil.copyfile(ROOT / package / "__init__.py", work / package / "__init__.py")
    for name in ("__init__", "correct", "faulty", "properties", "compare"):
        relative = bill / f"{name}.py"
        shutil.copyfile(ROOT / relative, work / relative)
    (work / "tests").mkdir()
    for path in SETS[group]:
        shutil.copy(ROOT / path, work / "tests")
    (work / "pyproject.toml").write_text(CONFIG, encoding="utf-8")


def check_diffs(reports: list[str], results: dict[str, str]) -> None:
    seen: set[str] = set()
    for report in reports:
        name, _, body = report.partition("\n")
        if name in seen or name not in results:
            raise ValueError(f"show の名前が重複しているか、一覧にありません。{name}")
        seen.add(name)
        expected = f"# {name}: {results[name]}\n{EXPECTED[name].diff()}"
        if body.rstrip("\n") != expected:
            raise ValueError(f"書き換えの中身が違います。{name}")
    if seen != results.keys():
        raise ValueError("書き換えの差分が不足しています。")


def measure(group: int, output: str) -> str:
    table, *reports = output.split("@@show ")
    results: dict[str, str] = {}
    missed = []
    for line in table.strip().splitlines():
        name, _, answer = line.strip().partition(": ")
        if name in results or name not in EXPECTED:
            raise ValueError(f"名前が重複しているか、一覧にありません。{name}")
        expected = EXPECTED[name].answer(group)
        if answer not in LABEL or (answer == "no tests" and expected != answer):
            raise ValueError(f"測定できません。{name} {answer}")
        if answer != expected:
            raise ValueError(f"{name} は「{LABEL[answer]}」、期待は「{LABEL[expected]}」です。")
        results[name] = answer
        if answer == "survived":
            missed.append(EXPECTED[name].function)
    if len(results) != 30 or results.keys() != EXPECTED.keys():
        raise ValueError("書き換えの一覧が 30 通りと一致しません。")
    # 書き換えは全組で共通なので、差分の取得と検査は組 1 だけで行う。
    if group == 1:
        check_diffs(reports, results)
    elif reports:
        raise ValueError("要求していない差分があります。")

    count = missed.count(correct.split_bill)
    detail = f"correct.py は 11 通り中 {count} 通りを見逃した。"
    if group == 5:
        return detail + f"properties.py は「{LABEL['no tests']}」が 16 通りあるため比較しません。"
    return detail + f"properties.py は 19 通り中 {len(missed) - count} 通りを見逃した。"


def run_mutmut(group: int) -> str:
    with TemporaryDirectory() as directory:
        work = Path(directory)
        prepare(work, group)
        names = list(EXPECTED) if group == 1 else []
        completed = containers.run(IMAGE, work, "sh", "-ec", RUN, "sh", *names, offline=True)
    if isinstance(completed, str):
        raise ValueError(completed)
    if completed.returncode:
        raise ValueError(f"終了コード {completed.returncode}\n{completed.stdout.strip()}")
    return measure(group, completed.stdout)


def run_tests(group: int, version: str) -> str:
    # 組ごと、版ごとに import し直す。Hypothesis の記録も共有しない。
    with TemporaryDirectory() as directory:
        env = dict(os.environ, HYPOTHESIS_STORAGE_DIRECTORY=directory)
        env.pop("PYTEST_ADDOPTS", None)
        completed = subprocess.run(
            [sys.executable, "-m", "vericoding.mutmut_faults", version, *SETS[group]],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            timeout=90,
            check=False,
        )
    answer = completed.stdout.strip().rpartition("\n")[2]
    if completed.returncode or answer not in ("survived", "killed"):
        raise ValueError(
            f"テスト用プロセスの終了コード {completed.returncode}\n{completed.stdout.strip()}"
        )
    return answer


def check_version(version: str, missed: tuple[int, ...]) -> str:
    details = []
    for group in SETS:
        try:
            answer = run_tests(group, version)
        except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
            raise ValueError(f"組 {group} で測定に失敗しました。{exc}") from exc
        if version == "correct" and answer != "survived":
            raise ValueError(f"組 {group} のテストが正しい版で失敗しました。")
        expected = "survived" if group in missed else "killed"
        if answer != expected:
            raise ValueError(f"組 {group} は「{LABEL[answer]}」、期待は「{LABEL[expected]}」です。")
        details.append(f"組 {group} {LABEL[answer]}")
    return "、".join(details)


def main() -> int:
    error = containers.setup_error(IMAGE, "mutmut")
    if error:
        print(error, file=sys.stderr)
        return 1

    try:
        check_version("correct", tuple(SETS))
    except ValueError as exc:
        print(f"NG 正しい版 {exc}", file=sys.stderr)
        return 1
    print("OK 正しい版で 5 組とも通りました。")

    failed = False
    for group in SETS:
        try:
            print(f"OK mutmut 組 {group} {run_mutmut(group)}")
        except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
            print(f"NG mutmut 組 {group} {exc}", file=sys.stderr)
            failed = True
    for version, (label, missed) in MISSED.items():
        try:
            print(f"OK {label} {check_version(version, missed)}")
        except ValueError as exc:
            print(f"NG {label} {exc}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
