import inspect
import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from vericoding import oracles_check as check
from vericoding.split_bill import compare, faulty

SOURCE = Path(__file__).resolve().parents[1] / "oracles" / "split_bill"
SAMPLES = Path(__file__).parent / "oracles"
GROUPS = (1, 2, 3, 5, 6, 7, 8)


def test_typescript_examples_and_rules() -> None:
    shared = (SOURCE / "tests/shared.ts").read_text(encoding="utf-8")
    bills = re.findall(r"\{ total: (\d+), people: (\d+) \}", shared)
    assert [(int(total), int(people)) for total, people in bills] == compare.EXAMPLES
    assert re.findall(r"name: '([^']+)'", shared) == [name for name, _ in compare.CHECKS]
    assert "TWO_RULES = RULES.slice(0, 2)" in shared


def test_authored_mutants_match_python_functions() -> None:
    changes = json.loads((SOURCE / "mutants/chosen.json").read_text(encoding="utf-8"))
    source = (SOURCE / "src/splitBill.ts").read_text(encoding="utf-8")
    names = [
        name.replace("_", "-")
        for name, function in inspect.getmembers(faulty, inspect.isfunction)
        if function.__module__ == faulty.__name__
    ]
    assert len(names) == 5
    assert sorted(item["id"] for item in changes) == sorted([*names, "same-remainder"])
    for item in changes:
        assert item["source"] == "src/splitBill.ts"
        assert source.count(item["find"]) == 1


def sample(group: int) -> str:
    # 実測の results.json から、照合に使う項目と baseline を抜き出した。
    return (SAMPLES / f"set{group}.json").read_text(encoding="utf-8")


@pytest.fixture
def replay(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> list[int]:
    # 組の選択と結果の受け渡しは実際のシェルに任せ、oracle-gaps だけを置き換える。
    command = tmp_path / "oracle-gaps"
    command.write_text(
        """#!/bin/sh
set -e
args="--package . --source src/splitBill.ts --seed 0 --no-store"
test "$*" = "$args --mutants mutants --contexts 2 --out $PWD/out"
test "$(readlink node_modules)" = /opt/oracles/node_modules
for file in src/splitBill.ts mutants/chosen.json package.json tsconfig.json vitest.config.ts; do
    test -f "$file"
done
cmp "$TEST" "$SOURCE/$TEST"
cmp tests/shared.ts "$SOURCE/tests/shared.ts"
set -- tests/*
test "$#" = 2
mkdir out
cp "$SAMPLE" out/results.json
echo "oracle-gaps"
if [ "$TEST" = "$FAIL_TEST" ]; then exit 2; fi
""",
        encoding="utf-8",
    )
    command.chmod(0o700)
    calls: list[int] = []
    monkeypatch.delenv("FAIL_TEST", raising=False)

    def run(image: str, work: Path, *args: str, offline: bool) -> subprocess.CompletedProcess[str]:
        assert image == "vericoding-oracles:0.0.11"
        assert offline
        assert work == SOURCE
        assert args[:2] == ("sh", "-ec")
        group = next(n for n in GROUPS if args[-1] == f"tests/set{n}.oracle.test.ts")
        calls.append(group)
        env = dict(
            os.environ,
            TMPDIR=str(tmp_path),
            PATH=f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
            SOURCE=str(work),
            TEST=args[-1],
            SAMPLE=str(SAMPLES / f"set{group}.json"),
        )
        return subprocess.run(args, cwd=work, env=env, capture_output=True, text=True, check=False)

    monkeypatch.setattr(check.containers, "setup_error", lambda image, directory: None)
    monkeypatch.setattr(check.containers, "run", run)
    return calls


def test_reproduce_both_tables(replay: list[int], capsys: pytest.CaptureFixture[str]) -> None:
    assert check.main() == 0
    assert sorted(replay) == list(GROUPS)
    output = capsys.readouterr()
    assert not output.err
    lines = output.out.splitlines()
    counts = [
        (2, 1, 5, 3),
        (5, 0, 3, 3),
        (5, 0, 3, 3),
        (3, 2, 3, 3),
        (3, 0, 5, 3),
        (6, 0, 3, 2),
        (8, 0, 3, 0),
    ]
    for group, line, totals in zip(GROUPS, lines, counts, strict=True):
        assert f"OK Oracles 組 {group}" in line
        for label, count in zip(
            ("killed", "not-judged", "not-observed", "crashed"), totals, strict=True
        ):
            assert f"{label} {count} 通り" in line


def test_one_failed_group(
    replay: list[int], capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FAIL_TEST", "tests/set5.oracle.test.ts")
    assert check.main() != 0
    assert sorted(replay) == list(GROUPS)
    output = capsys.readouterr()
    assert "NG Oracles 組 5" in output.err
    assert "終了コード 2" in output.err
    assert output.out.count("OK ") == 6


def test_nonzero_exit_even_with_complete_results() -> None:
    with pytest.raises(ValueError):
        check.measure(2, 2, sample(2))


@pytest.mark.parametrize("output", ["", "{", "null", "[]", '{"status":"refused"}'])
def test_unreadable_report(output: str) -> None:
    with pytest.raises(ValueError):
        check.measure(2, 0, output)


@pytest.mark.parametrize(
    ("key", "value"),
    [("passed", 0), ("failed", 1), ("skipped", 1), ("file", "tests/set1.oracle.test.ts")],
)
def test_failed_baseline(key: str, value: object) -> None:
    data = json.loads(sample(2))
    data["baseline"][0][key] = value
    with pytest.raises(ValueError):
        check.measure(2, 0, json.dumps(data))


def test_incomplete_measurements() -> None:
    data = json.loads(sample(2))
    for change in [
        {"provisional": True},
        {"baseline": []},
        {"baseline": data["baseline"] * 2},
        {"nondeterministic": ["set2"]},
        {"results": None},
    ]:
        with pytest.raises(ValueError):
            check.measure(2, 0, json.dumps(data | change))
    for key in ("provisional", "baseline", "nondeterministic", "results"):
        with pytest.raises(ValueError):
            check.measure(2, 0, json.dumps({k: v for k, v in data.items() if k != key}))


def test_missing_extra_duplicate_or_unknown_mutation() -> None:
    data = json.loads(sample(2))
    rows = data["results"]
    extra = rows[-1] | {"id": "authored:unknown"}
    for bad in [
        rows[:-1],
        [*rows, extra],
        [*rows, rows[0]],
        [*rows[:-1], rows[0]],
        [*rows[:-1], extra],
    ]:
        with pytest.raises(ValueError):
            check.measure(2, 0, json.dumps(data | {"results": bad}))


@pytest.mark.parametrize("field", ["line", "operator", "original", "replacement"])
def test_same_id_but_different_change(field: str) -> None:
    data = json.loads(sample(2))
    for row in data["results"]:
        original = row[field]
        row[field] = 99 if field == "line" else original + "!"
        with pytest.raises(ValueError):
            check.measure(2, 0, json.dumps(data))
        row[field] = original


@pytest.mark.parametrize("group", GROUPS)
def test_every_answer_and_law(group: int) -> None:
    data = json.loads(sample(group))
    alternatives: list[dict[str, object]] = [
        {"outcome": "killed", "laws": ["足すと合計"]},
        {"outcome": "killed", "laws": ["人数分ある"]},
        {"outcome": "crashed"},
        {"outcome": "survived", "class": "not-judged"},
        {"outcome": "survived", "class": "not-observed"},
    ]
    for i, row in enumerate(data["results"]):
        change = {k: v for k, v in row.items() if k not in {"outcome", "class", "laws"}}
        for answer in alternatives:
            if change | answer != row:
                data["results"][i] = change | answer
                with pytest.raises(ValueError):
                    check.measure(group, 0, json.dumps(data))
        data["results"][i] = row


@pytest.mark.parametrize(
    ("index", "fields"),
    [
        (0, {"laws": []}),
        (0, {"laws": ["足すと合計", "人数分ある"]}),
        (0, {"laws": None}),
        (1, {"outcome": "unreached"}),
        (1, {"outcome": "survived", "class": "crashed"}),
        (6, {"outcome": "does-not-apply"}),
        (6, {"outcome": "not-judged"}),
        (6, {"class": "unknown"}),
        (6, {"class": None}),
    ],
)
def test_invalid_outcome(index: int, fields: dict[str, object]) -> None:
    data = json.loads(sample(5))
    data["results"][index].update(fields)
    with pytest.raises(ValueError):
        check.measure(5, 0, json.dumps(data))


def test_same_counts_but_different_survivors() -> None:
    data = json.loads(sample(5))
    rows = data["results"]
    rows[6]["class"], rows[8]["class"] = rows[8]["class"], rows[6]["class"]
    with pytest.raises(ValueError):
        check.measure(5, 0, json.dumps(data))
