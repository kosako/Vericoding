import json
import os
import subprocess
import tomllib
from pathlib import Path

import pytest

from vericoding import mutmut_check as check
from vericoding import mutmut_faults
from vericoding.split_bill import correct, faulty
from vericoding.split_bill.compare import Split

SAMPLES = Path(__file__).parent / "mutmut"
SHOW = json.loads((SAMPLES / "show.json").read_text(encoding="utf-8"))
TESTS = {
    1: ["test_set1.py"],
    2: ["test_set2.py"],
    3: ["test_set3.py"],
    4: ["test_split_bill.py", "test_compare.py"],
    5: ["test_set5.py"],
}


def sample(stem: str) -> str:
    return (SAMPLES / f"{stem}.txt").read_text(encoding="utf-8")


def first_group() -> str:
    return sample("set1") + "".join(
        f"@@show {name}\n" + "\n".join(lines) + "\n" for name, lines in SHOW.items()
    )


@pytest.fixture
def replay(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[int]:
    # 実際のシェルを動かし、mutmut の部分だけ実測の出力を返す。
    monkeypatch.delenv("FAIL", raising=False)
    for name, lines in SHOW.items():
        (tmp_path / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
    command = tmp_path / "mutmut"
    command.write_text(
        """#!/bin/sh
case "$*" in
    run) ;;
    'results --all true') cat "$TABLE" ;;
    'show '*) cat "$TMPDIR/$2" ;;
    *) exit 2 ;;
esac
if [ "$1" = "$FAIL" ]; then exit 1; fi
""",
        encoding="utf-8",
    )
    command.chmod(0o700)
    calls: list[int] = []

    def run(image: str, work: Path, *args: str, offline: bool) -> subprocess.CompletedProcess[str]:
        assert image == "vericoding-mutmut:3.10.0"
        assert offline
        tests = sorted(p.name for p in (work / "tests").iterdir())
        group = next(i for i, files in TESTS.items() if sorted(files) == tests)
        calls.append(group)
        for name in tests:
            folder = "tests" if group == 4 else "mutmut/sets"
            assert (work / "tests" / name).read_bytes() == (check.ROOT / folder / name).read_bytes()
        config = tomllib.loads((work / "pyproject.toml").read_text(encoding="utf-8"))
        assert config["tool"]["mutmut"] == {
            "source_paths": ["src/"],
            "only_mutate": [
                "src/vericoding/split_bill/correct.py",
                "src/vericoding/split_bill/properties.py",
            ],
            "pytest_add_cli_args_test_selection": ["tests/"],
        }
        files = {str(p.relative_to(work)) for p in work.rglob("*") if p.is_file()}
        assert files == {
            "pyproject.toml",
            "src/vericoding/__init__.py",
            "src/vericoding/split_bill/__init__.py",
            "src/vericoding/split_bill/correct.py",
            "src/vericoding/split_bill/properties.py",
            "src/vericoding/split_bill/faulty.py",
            "src/vericoding/split_bill/compare.py",
            *(f"tests/{name}" for name in tests),
        }
        assert args[:2] == ("sh", "-ec")
        assert list(args[4:]) == (list(SHOW) if group == 1 else [])
        env = dict(
            os.environ,
            PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
            TMPDIR=str(tmp_path),
            TABLE=str(SAMPLES / f"set{group}.txt"),
        )
        return subprocess.run(args, cwd=work, env=env, capture_output=True, text=True, check=False)

    monkeypatch.setattr(check.containers, "setup_error", lambda image, directory: None)
    monkeypatch.setattr(check.containers, "run", run)
    return calls


def test_reproduce_both_tables(replay: list[int], capsys: pytest.CaptureFixture[str]) -> None:
    # 人が選んだ誤りは 25 通りとも本物の pytest で検査する。
    assert check.main() == 0
    assert replay == [1, 2, 3, 4, 5]
    output = capsys.readouterr().out
    assert output.count("OK ") == 11
    for group, (split, properties) in enumerate([(3, 8), (0, 7), (0, 7), (0, 6), (0, None)], 1):
        line = next(line for line in output.splitlines() if f"mutmut 組 {group}" in line)
        assert f"11 通り中 {split} 通り" in line
        if properties is None:
            assert "16 通り" in line
        else:
            assert f"19 通り中 {properties} 通り" in line
    for label, missed in [
        ("余りを切り捨てる", {1}),
        ("1 人が全額を払う", {5}),
        ("余りを末尾から持つ", {1, 5}),
        ("20 人で打ち切る", {1, 2, 3, 5}),
        ("50 人で打ち切る", {1, 2, 3, 4, 5}),
    ]:
        line = next(line for line in output.splitlines() if label in line)
        for group in range(1, 6):
            answer = "見逃した" if group in missed else "気づいた"
            assert f"組 {group} {answer}" in line


@pytest.mark.parametrize("command", ["run", "results", "show"])
def test_nonzero_exit_even_with_complete_output(
    replay: list[int], monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    monkeypatch.setenv("FAIL", command)
    with pytest.raises(ValueError, match="終了コード"):
        check.run_mutmut(1)


@pytest.mark.parametrize("stem", ["clean_fails", "timeout"])
def test_incomplete_measurements(stem: str) -> None:
    with pytest.raises(ValueError, match="測定"):
        check.measure(1, sample(stem))


@pytest.mark.parametrize(
    "answer", ["timeout", "suspicious", "skipped", "segfault", "not checked", "unknown", "no tests"]
)
@pytest.mark.parametrize("original", ["killed", "survived"])
def test_invalid_status(answer: str, original: str) -> None:
    with pytest.raises(ValueError, match="測定"):
        check.measure(2, sample("set2").replace(": " + original, ": " + answer, 1))


def test_only_the_sixteen_unused_mutations_can_have_no_tests() -> None:
    table = sample("set5")
    with pytest.raises(ValueError):
        check.measure(5, table.replace(": no tests", ": killed", 1))
    with pytest.raises(ValueError, match="測定"):
        check.measure(5, table.replace(": killed", ": no tests", 1))


def test_same_counts_but_different_answers() -> None:
    table = sample("set2").replace("yen__mutmut_1: killed", "yen__mutmut_1: swapped")
    table = table.replace(": survived", ": killed", 1).replace(": swapped", ": survived")
    with pytest.raises(ValueError):
        check.measure(2, table)


def test_missing_extra_or_duplicate_mutations() -> None:
    table = sample("set2")
    first, _, *rest = table.splitlines(keepends=True)
    for bad in (
        table + first,
        table + first.replace("_1:", "_31:"),
        table[len(first) :],
        first + first + "".join(rest),
    ):
        with pytest.raises(ValueError):
            check.measure(2, bad)


def test_same_number_but_different_change() -> None:
    output = first_group()
    for before, after in [
        ("+    base, remainder = None", "+    base, remainder = 0"),
        ("-    base, remainder = divmod(total, people)", "-    base, remainder = None"),
        ("@@ -1,3 +1,3 @@", "@@ -2,3 +2,3 @@"),
    ]:
        with pytest.raises(ValueError, match="書き換え"):
            check.measure(1, output.replace(before, after, 1))


def test_missing_or_repeated_diff() -> None:
    start, last = first_group().rsplit("@@show ", 1)
    for bad in (start, first_group() + "@@show " + last):
        with pytest.raises(ValueError):
            check.measure(1, bad)


@pytest.mark.parametrize(
    "version",
    [
        faulty.drop_remainder,
        faulty.one_pays_all,
        faulty.remainder_from_last,
        faulty.capped_at_20,
        faulty.capped_at_50,
    ],
)
def test_replacement(monkeypatch: pytest.MonkeyPatch, version: Split) -> None:
    original = correct.split_bill
    monkeypatch.setattr(correct, "split_bill", original)
    mutmut_faults.select_version(version.__name__)
    assert faulty.split_bill is original
    for people in (1, 3, 20, 21, 50, 51):
        for total in (0, 2, 100, 5100):
            assert correct.split_bill(total, people) == version(total, people)


@pytest.mark.parametrize(
    "source",
    [
        "import missing_module_for_split_bill",
        "",
        "def test_error(): raise ValueError()",
        "def test_both(): assert False\ndef test_error(): raise ValueError()",
        "def test_import(): import broken_module",
        "def test_import(): import missing_module_for_split_bill",
        "def setup_module(): assert False\ndef test_ok(): pass",
    ],
)
def test_test_errors_are_not_detections(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    (tmp_path / "broken_module.py").write_text("assert False", encoding="utf-8")
    path = tmp_path / "test_bad.py"
    path.write_text(source, encoding="utf-8")
    monkeypatch.setitem(check.SETS, 1, (str(path),))
    with pytest.raises(ValueError):
        check.run_tests(1, "drop_remainder")


def test_failing_original_stops_before_mutations(
    replay: list[int], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail_last(group: int, version: str) -> str:
        assert version == "correct"
        return "killed" if group == 5 else "survived"

    monkeypatch.setattr(check, "run_tests", fail_last)
    assert check.main() != 0
    assert "NG 正しい版" in capsys.readouterr().err
    assert not replay


def test_mutmut_failure_alone_affects_exit_code(
    replay: list[int], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(check, "check_version", lambda version, missed: "")
    monkeypatch.setenv("FAIL", "show")
    assert check.main() != 0
    assert "NG mutmut 組 1" in capsys.readouterr().err


def test_fault_mismatch_alone_affects_exit_code(
    replay: list[int], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(check, "run_tests", lambda group, version: "survived")
    assert check.main() != 0
    errors = capsys.readouterr().err
    assert "NG mutmut" not in errors
    assert "NG 余りを切り捨てる" in errors
