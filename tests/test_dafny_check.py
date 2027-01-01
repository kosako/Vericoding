import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from vericoding import containers
from vericoding import dafny_check as check

# 実測ログのファイル名と位置を、改名と先頭コメントの追加に合わせた。
SUCCESS = """
Dafny program verifier finished with 4 verified, 0 errors
"""
GAP = """split_first_takes_all.dfy(16,0): Error: a postcondition could not be proved \
on this return path
   |
16 | {
   | ^

split_first_takes_all.dfy(14,10): Related location: this is the postcondition \
that could not be proved
   |
14 |   ensures forall i, j :: 0 <= i < j < |pays| ==>
   |           ^^^^^^


Dafny program verifier finished with 2 verified, 1 error
"""
TIMEOUT = """split_all_equal.dfy(7,7): Error: Verification of 'Split' timed out after 30 seconds. \
(the limit can be increased using --verification-time-limit)
  |
7 | method Split(total: nat, people: nat)
  |        ^^^^^


Dafny program verifier finished with 2 verified, 0 errors, 1 time out
"""

# 0 除算は指摘と対象行から組み立てた例。
ZERO = """divide_allow_zero_people.dfy(7,17): Error: possible division by zero
  |
7 |   share := total / people;
  |                  ^


Dafny program verifier finished with 0 verified, 1 error
"""


@pytest.mark.parametrize(
    ("code", "output", "ok"),
    [
        (0, SUCCESS, True),
        (4, SUCCESS, False),
        (0, "", False),
        (0, SUCCESS * 2, False),
        (0, SUCCESS.replace("4 verified", "0 verified"), False),
        (0, SUCCESS.replace("0 errors", "1 error"), False),
        (0, SUCCESS.replace("0 errors", "0 errors, 1 time out"), False),
        (0, "Error: syntax error\n" + SUCCESS, False),
    ],
)
def test_success_requires_verification(code: int, output: str, ok: bool) -> None:
    name = "split_bill/split.dfy"
    assert check.matches(check.EXAMPLES / name, check.EXPECTED[name], code, output) is ok


@pytest.mark.parametrize(
    ("code", "output", "ok"),
    [
        (4, GAP, True),
        (4, GAP.replace("(14,10)", "(12,10)").replace("14 |", "12 |"), False),
        (4, GAP.replace("(14,10)", "(999,10)"), False),
        (4, GAP.replace("split_first_takes_all", "split"), False),
        (4, GAP.replace("1 error", "2 errors"), False),
        (4, GAP.replace("1 error", "1 error, 1 time out"), False),
        (4, GAP.replace("a postcondition could not be proved", "syntax error"), False),
        (4, "other.dfy(1,0): Error: syntax error\n" + GAP, False),
        (4, GAP.replace("Related location:", "Warning:"), False),
        (4, TIMEOUT, False),
        (0, GAP, False),
        (1, GAP, False),
        (0, SUCCESS, False),
    ],
)
def test_only_the_expected_postcondition(code: int, output: str, ok: bool) -> None:
    name = "split_bill/split_first_takes_all.dfy"
    assert check.matches(check.EXAMPLES / name, check.EXPECTED[name], code, output) is ok


def test_count_postcondition() -> None:
    output = """
split_with_count.dfy(16,0): Error: a postcondition could not be proved on this return path
   |
16 | {
   | ^

split_with_count.dfy(10,17): Related location: this is the postcondition that could not be proved
   |
10 |   ensures |pays| == people
   |                  ^^


Dafny program verifier finished with 2 verified, 1 error
"""
    name = "split_bill/split_with_count.dfy"
    path, expected = check.EXAMPLES / name, check.EXPECTED[name]
    assert check.matches(path, expected, 4, output)
    assert not check.matches(path, expected, 4, output.replace("(10,17)", "(11,20)"))


def test_nested_proposition_does_not_change_the_promise() -> None:
    output = """
at_least_zero.dfy(33,0): Error: a postcondition could not be proved on this return path
   |
33 | {
   | ^

at_least_zero.dfy(32,18): Related location: this is the postcondition that could not be proved
   |
32 |   ensures Possible(s, least)
   |                   ^

scene.dfy(24,34): Related location: this proposition could not be proved
   |
24 |   Sum(w.held) + w.inDeck + w.mine == ALL
   |                                   ^^


Dafny program verifier finished with 6 verified, 1 error
"""
    name = "hidden_points/at_least_zero.dfy"
    path, expected = check.EXAMPLES / name, check.EXPECTED[name]
    assert check.matches(path, expected, 4, output)
    assert not check.matches(path, expected, 4, output.replace("(32,18)", "(31,21)"))
    assert not check.matches(path, expected, 4, output.replace("this proposition", "another"))
    for prefix in ("scene.dfy(24,34): Error:", "Error:", "scene.dfy:"):
        error = output.replace("scene.dfy(24,34):", prefix)
        assert not check.matches(path, expected, 4, error)
    outer = "this is the postcondition that could not be proved"
    nested = "this proposition could not be proved"
    assert not check.matches(path, expected, 4, output.replace(outer, nested))


def test_uses_current_source_including_continuation(tmp_path: Path) -> None:
    name = "split_bill/split_first_takes_all.dfy"
    path = tmp_path / Path(name).name
    source = (check.EXAMPLES / name).read_text(encoding="utf-8")
    path.write_text("// extra line\n" + source, encoding="utf-8")
    shifted = GAP.replace("(16,0)", "(17,0)").replace("(14,10)", "(15,10)")
    assert check.matches(path, check.EXPECTED[name], 4, shifted)
    path.write_text(source.replace("pays[j] + 1", "pays[j] + 2"), encoding="utf-8")
    assert not check.matches(path, check.EXPECTED[name], 4, GAP)


def test_division_by_zero_needs_both_message_and_statement() -> None:
    name = "split_bill/divide_allow_zero_people.dfy"
    path, expected = check.EXAMPLES / name, check.EXPECTED[name]
    assert check.matches(path, expected, 4, ZERO)
    assert not check.matches(path, expected, 4, ZERO.replace("(7,17)", "(8,16)"))
    assert not check.matches(path, expected, 4, ZERO.replace("possible division by zero", "syntax"))


def test_card_bank_shortage_points_to_second_line() -> None:
    output = """deal_first_come.dfy(23,0): Error: a postcondition could not be proved \
on this return path
   |
23 | {
   | ^

deal_first_come.dfy(22,4): Related location: this is the postcondition that could not be proved
   |
22 |     forall i :: 0 <= i < |got| ==> got[i] == 0
   |     ^^^^^^


Dafny program verifier finished with 3 verified, 1 error
"""
    name = "card_bank/deal_first_come.dfy"
    path, expected = check.EXAMPLES / name, check.EXPECTED[name]
    assert check.matches(path, expected, 4, output)
    assert not check.matches(path, expected, 4, output.replace("(22,4)", "(21,2)"))
    assert not check.matches(path, expected, 4, output.replace("(22,4)", "(20,4)"))


def test_card_bank_failure_in_caller_not_included_file() -> None:
    output = """play_missing_promise.dfy(31,0): Error: a postcondition could not be proved \
on this return path
   |
31 | {
   | ^

play_missing_promise.dfy(29,21): Related location: this is the postcondition \
that could not be proved
   |
29 |   ensures after.bank >= 0
   |                      ^^


Dafny program verifier finished with 7 verified, 1 error
"""
    name = "card_bank/play_missing_promise.dfy"
    path, expected = check.EXAMPLES / name, check.EXPECTED[name]
    assert check.matches(path, expected, 4, output)
    included = output.replace("play_missing_promise.dfy(29", "deal_missing_promise.dfy(29")
    assert not check.matches(path, expected, 4, included)


@pytest.mark.parametrize(
    ("name", "extra"),
    [
        ("split_bill/split.dfy", False),
        ("card_bank/deal.dfy", False),
        ("split_bill/deal.dfy", True),
        ("card_bank/split.dfy", True),
        ("other/deal.dfy", True),
        ("extra.dfy", True),
    ],
)
def test_inventory_must_match(
    tmp_path: Path,
    name: str,
    extra: bool,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(check, "EXAMPLES", tmp_path)
    for filename in check.EXPECTED:
        (tmp_path / filename).parent.mkdir(exist_ok=True)
        (tmp_path / filename).touch()
    path = tmp_path / name
    if extra:
        path.parent.mkdir(exist_ok=True)
        path.touch()
    else:
        path.unlink()
    with patch.object(containers, "container") as run:
        assert check.main() != 0
        run.assert_not_called()
    assert name in capsys.readouterr().err


@pytest.mark.parametrize(
    ("responses", "hint"),
    [
        ([FileNotFoundError()], "brew install container"),
        ([subprocess.CompletedProcess([], 1)], "container system start"),
        (
            [subprocess.CompletedProcess([], 0), subprocess.CompletedProcess([], 1)],
            "container build -t vericoding-dafny:4.11.0 dafny",
        ),
    ],
)
def test_setup_errors(
    responses: list[object], hint: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with patch.object(containers, "container", side_effect=responses):
        assert check.main() != 0
    (line,) = capsys.readouterr().err.splitlines()
    assert line.endswith(hint)


def test_timeout_cleans_up_the_named_container() -> None:
    with patch.object(subprocess, "run") as run:
        run.side_effect = [
            subprocess.TimeoutExpired("container", 90),
            subprocess.CompletedProcess([], 0),
            subprocess.CompletedProcess([], 0),
        ]
        assert check.verify("split_bill/split_all_equal.dfy") == "時間切れ"
    start, stop, delete = run.call_args_list
    argv = start.args[0]
    assert argv[:9] == [
        "container",
        "run",
        "--rm",
        "--progress",
        "none",
        "--memory",
        "2g",
        "--cpus",
        "2",
    ]
    assert start.kwargs["timeout"] > 0
    assert not start.kwargs.get("shell")
    name = argv[argv.index("--name") + 1]
    assert name and stop.args[0] == ["container", "stop", name]
    assert delete.args[0] == ["container", "delete", "--force", name]
    assert f"type=bind,source={check.EXAMPLES / 'split_bill'},target=/work,readonly" in argv
    assert argv[-6:] == [
        "vericoding-dafny:4.11.0",
        "verify",
        "--isolate-assertions",
        "--verification-time-limit",
        "10",
        "split_all_equal.dfy",
    ]


@pytest.mark.parametrize(
    ("listings", "warning"),
    [
        (["vericoding-test-other\n"], None),
        (["vericoding-test\n", "vericoding-test\n", ""], None),
        (["other\nvericoding-test\n"] * 4, "残っています"),
        ([subprocess.CompletedProcess([], 1, "service unavailable")], "service unavailable"),
        ([subprocess.TimeoutExpired("container list", 5)], "timed out"),
    ],
)
def test_timeout_checks_removal_after_delete_fails(
    listings: list[object], warning: str | None
) -> None:
    name = "vericoding-test"
    responses = [
        subprocess.TimeoutExpired("container run", 90),
        subprocess.CompletedProcess([], 0),
        subprocess.CompletedProcess(
            [], 1, f'Error: notFound: "container with ID {name} not found"'
        ),
        *(
            subprocess.CompletedProcess([], 0, item) if isinstance(item, str) else item
            for item in listings
        ),
    ]
    with (
        patch.object(containers, "uuid4") as uuid,
        patch.object(containers, "container", side_effect=responses) as run,
        patch("time.sleep") as sleep,
    ):
        uuid.return_value.hex = "test"
        reason = check.verify("split_bill/split.dfy")

    assert reason is not None and reason.startswith("時間切れ")
    if warning is None:
        assert reason == "時間切れ"
    else:
        assert name in reason and warning in reason
    checks = run.call_args_list[3:]
    assert len(checks) == len(listings)
    assert all(call.args == ("list", "--all", "--quiet") for call in checks)
    assert sum(call.args[0] for call in sleep.call_args_list) >= len(listings) - 1


@pytest.mark.parametrize(("output", "code"), [(GAP, 0), (TIMEOUT, 1)])
def test_main_checks_every_file_and_reports_any_mismatch(
    output: str,
    code: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    names = {"split_bill/split.dfy", "split_bill/split_first_takes_all.dfy", "card_bank/deal.dfy"}
    for name in names:
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_bytes((check.EXAMPLES / name).read_bytes())
    monkeypatch.setattr(check, "EXPECTED", {name: check.EXPECTED[name] for name in names})
    monkeypatch.setattr(check, "EXAMPLES", tmp_path)

    def invoke(*args: str, timeout: int) -> subprocess.CompletedProcess[str]:
        assert "--network" not in args
        if args[-1] == "split_first_takes_all.dfy":
            return subprocess.CompletedProcess(args, 4, output)
        return subprocess.CompletedProcess(args, 0, SUCCESS)

    with (
        patch.object(containers, "setup_error", return_value=None),
        patch.object(containers, "container", side_effect=invoke) as run,
    ):
        assert check.main() == code
        assert {
            (call.args[call.args.index("--mount") + 1], call.args[-1])
            for call in run.call_args_list
        } == {
            (f"type=bind,source={path.parent},target=/work,readonly", path.name)
            for path in tmp_path.rglob("*.dfy")
        }
    captured = capsys.readouterr()
    assert "OK card_bank/deal.dfy" in captured.out
    assert "OK split_bill/split.dfy" in captured.out
    if code:
        assert "NG split_bill/split_first_takes_all.dfy" in captured.err
