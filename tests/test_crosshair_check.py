import inspect
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from vericoding import containers
from vericoding import crosshair_check as check
from vericoding.split_bill import contracts, correct, faulty
from vericoding.split_bill.compare import Split

# 実測ログのパス、行番号、関数名を現在の配置に合わせた。
# 既定と 10 秒の出力が同じ 4 関数では、10 秒のログを兼用する。
SAMPLES = Path(__file__).parent / "crosshair"
BOTH = ["split_bill", "drop_remainder", "one_pays_all", "remainder_from_last"]
CAPPED = ["capped_at_20", "capped_at_50"]
BOUNDED = ["split_bill_up_to_30", "capped_at_20_up_to_30", "capped_at_50_up_to_30"]


def sample(name: str) -> str:
    return (SAMPLES / f"{name}.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("contract", "split", "people"),
    [
        (contracts.check_split_bill, correct.split_bill, 51),
        (contracts.check_drop_remainder, faulty.drop_remainder, 51),
        (contracts.check_one_pays_all, faulty.one_pays_all, 51),
        (contracts.check_remainder_from_last, faulty.remainder_from_last, 51),
        (contracts.check_capped_at_20, faulty.capped_at_20, 51),
        (contracts.check_capped_at_50, faulty.capped_at_50, 51),
        (contracts.check_split_bill_up_to_30, correct.split_bill, 21),
        (contracts.check_capped_at_20_up_to_30, faulty.capped_at_20, 21),
        (contracts.check_capped_at_50_up_to_30, faulty.capped_at_50, 21),
    ],
)
def test_contract_calls_named_version(contract: Split, split: Split, people: int) -> None:
    # 30 人以下では正しい版と 50 人で打ち切る版の戻り値が同じなので、呼び先も調べる。
    with patch(f"{split.__module__}.{split.__name__}", wraps=split) as called:
        assert contract(100, people) == split(100, people)
        called.assert_called_once_with(100, people)


@pytest.mark.parametrize("mismatch", [False, True])
def test_all_measurements(mismatch: bool, capsys: pytest.CaptureFixture[str]) -> None:
    def invoke(*args: str, timeout: int) -> subprocess.CompletedProcess[str]:
        assert args[:7] == ("run", "--rm", "--progress", "none", "--memory", "2g", "--cpus")
        assert args[7] == "2" and timeout == 90
        assert "--network" not in args
        assert args[args.index("--mount") + 1] == (
            f"type=bind,source={Path(__file__).resolve().parents[1] / 'src'},target=/work,readonly"
        )
        assert args[args.index("--env") + 1] == "PYTHONPATH=/work"
        command = args[args.index("vericoding-crosshair:0.0.119") + 1 :]
        assert command[:2] == ("check", "--report_all")
        assert command[2:-1] in ((), ("--per_condition_timeout", "10"))
        name = command[-1].removeprefix("vericoding.split_bill.contracts.check_")
        default = not command[2:-1]
        setting = "default" if default and name in CAPPED else "10s"
        if mismatch and name == "capped_at_50" and default:
            setting = "10s"
        output = sample(f"{name}-{setting}")
        return subprocess.CompletedProcess(args, int("error:" in output), output)

    with (
        patch.object(containers, "setup_error", return_value=None),
        patch.object(containers, "container", side_effect=invoke) as run,
    ):
        assert check.main() == int(mismatch)
    assert run.call_count == 15
    assert {
        (call.args[-1], "--per_condition_timeout" in call.args) for call in run.call_args_list
    } == {
        (f"vericoding.split_bill.contracts.check_{name}", timed)
        for timed, names in [(False, BOTH + CAPPED), (True, BOTH + CAPPED + BOUNDED)]
        for name in names
    }
    captured = capsys.readouterr()
    assert captured.out.count("OK ") == 15 - int(mismatch)
    assert "0 円を 21 人" in captured.out and "21 円を 21 人" in captured.out
    if mismatch:
        assert "NG check_capped_at_50" in captured.err
    else:
        assert not captured.err


DROP = sample("drop_remainder-10s")
CALL = "error: false when calling check_drop_remainder(1, 2) (which returns [0, 0])"
CASE = check.Case(contracts.check_drop_remainder, 10, check.DROP)


@pytest.mark.parametrize(
    ("code", "output"),
    [
        (0, ""),
        (0, "WARNING: Targets found, but contain no checkable functions.\n"),
        (1, 'crosshair.fnutil.NotFound: Name "check_missing" not found on object "<module>"'),
        (1, DROP.replace(CALL, "error: '(' was never closed (<string>, line 1)")),
        (
            1,
            DROP.replace(
                CALL,
                "error: Error while evaluating post condition: NameError: name "
                "'no_such_promise' is not defined when calling check_typo(0, 1) "
                "(which returns [0])",
            ),
        ),
        (1, DROP.replace("Not confirmed.", "Unable to meet precondition.", 1)),
        (1, DROP.replace("Not confirmed.", "Unknown.", 1)),
        (1, DROP.replace("info:", "error:", 1)),
        (1, DROP.replace("check_drop_remainder", "check_one_pays_all")),
        (1, DROP.replace("contracts.py", "other.py")),
        (1, DROP.replace(":28:", ":16:")),
        (1, DROP.replace(":28:", ":30:")),
        (1, DROP + DROP.splitlines()[0]),
        (1, DROP + "unexpected\n"),
        (1, DROP.split("\n", 1)[1]),
        (1, DROP.replace("(1, 2)", "(-1, 2)")),
        (1, DROP.replace("(1, 2)", "(1, 0)")),
        (1, DROP.replace("(1, 2)", "(1, 1000001)")),
        (1, DROP.replace("(1, 2)", "(0, 2)")),
        (1, DROP.replace("[0, 0]", "[1, 0]")),
        (0, DROP),
        (2, DROP),
    ],
)
def test_invalid_measurement(code: int, output: str) -> None:
    with patch.object(
        containers, "run", return_value=subprocess.CompletedProcess([], code, output)
    ):
        ok, detail = check.verify(CASE)
    assert not ok
    assert "測定の失敗" in detail


def test_replay_for_the_reported_property_and_range() -> None:
    case = next(c for c in check.EXPECTED if c.function is contracts.check_capped_at_20_up_to_30)
    output = sample("capped_at_20_up_to_30-10s")
    # 0 円なら人数分なくても、足すと合計になる。
    first, second, *_ = output.splitlines()
    wrong = output.replace(second, first.replace(":100:", ":101:"))
    assert check.measure(case, 1, wrong)[1].answer == check.Answer.FAILED
    outside = output.replace("(0, 21)", "(0, 31)")
    assert check.measure(case, 1, outside)[0].answer == check.Answer.FAILED


def test_accepts_other_inputs_and_matches_by_source_line() -> None:
    output = DROP.replace("(1, 2)", "(5, 3)").replace("[0, 0]", "[1, 1, 1]")
    reversed_lines = "\n".join(reversed(output.splitlines()))
    results = check.measure(CASE, 1, reversed_lines)
    assert tuple(result.answer for result in results) == CASE.expected
    assert results[1].example == (5, 3)


def test_follows_post_lines_but_rejects_a_different_property() -> None:
    source, first = inspect.getsourcelines(CASE.function)
    source.insert(source.index("    pre: people >= 1\n") + 1, "\n")
    with patch.object(inspect, "getsourcelines", return_value=(source, first)):
        shifted = DROP
        for number in range(31, 27, -1):
            shifted = shifted.replace(f":{number}:", f":{number + 1}:")
        results = check.measure(CASE, 1, shifted)
        assert tuple(result.answer for result in results) == CASE.expected
        with pytest.raises(ValueError):
            check.measure(CASE, 1, DROP)
        source[:] = [line.replace("adds_up_to_total", "other") for line in source]
        with pytest.raises(ValueError):
            check.measure(CASE, 1, shifted)


def test_unknown_is_not_confirmation() -> None:
    output = sample("split_bill-10s").replace("Not confirmed.", "Confirmed over all paths.")
    case = check.Case(contracts.check_split_bill, 10, check.UNKNOWN)
    with patch.object(containers, "run", return_value=subprocess.CompletedProcess([], 0, output)):
        ok, _ = check.verify(case)
        assert not ok
    with pytest.raises(ValueError):
        check.measure(case, 1, output)


def test_missing_expectation_stops_before_setup(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(contracts, "another_function", contracts.check_split_bill, raising=False)
    with patch.object(containers, "container") as run:
        assert check.main() != 0
        run.assert_not_called()
    assert "another_function" in capsys.readouterr().err


def test_build_hint(capsys: pytest.CaptureFixture[str]) -> None:
    responses = [subprocess.CompletedProcess([], code, "") for code in (0, 1)]
    with patch.object(containers, "container", side_effect=responses):
        assert check.main() != 0
    assert "container build -t vericoding-crosshair:0.0.119 crosshair" in capsys.readouterr().err
