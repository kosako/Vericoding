import re
import subprocess
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pytest

from vericoding import containers
from vericoding import quint_check as check

# 実測の標準出力と標準エラーを合わせ、起動ログと検査途中の進捗を省いた。
SAMPLES = Path(__file__).parent / "quint"
SOURCE = Path(__file__).resolve().parents[1] / "quint" / "last_card"
IMAGE = "vericoding-quint:0.35.1"
STOCK = "stock_is_not_negative"
TOTAL = "cards_add_up"


def sample(name: str) -> str:
    return (SAMPLES / f"{name}.txt").read_text(encoding="utf-8")


def recorded_commands() -> dict[tuple[str, ...], str]:
    commands: dict[tuple[str, ...], str] = {}
    for design in ("look_then_take", "write_back", "take_at_once"):
        for cards in (1, 19):
            module = f"{design}_{cards}"
            args = (f"/work/{design}.qnt", "--main", module, "--invariants", STOCK, TOTAL)
            run = ("run", *args, "--backend", "rust", "--seed", "1", "--max-samples", "10000")
            commands[run] = f"{module}-run"
            if module == "look_then_take_19":
                for limit in ("39", "40"):
                    commands[(*run, "--max-steps", limit)] = f"{module}-run-{limit}"
            for method in ("apalache", "tlc"):
                commands[("verify", *args, "--backend", method)] = f"{module}-{method}"
    return commands


@pytest.mark.parametrize("mismatch", [False, True])
def test_all_measurements(mismatch: bool, capsys: pytest.CaptureFixture[str]) -> None:
    commands = recorded_commands()

    def invoke(*args: str, timeout: int) -> subprocess.CompletedProcess[str]:
        assert timeout == 90
        assert args[:8] == ("run", "--rm", "--progress", "none", "--memory", "2g", "--cpus", "2")
        assert args[8] == "--name"
        assert args[10:15] == (
            "--mount",
            f"type=bind,source={SOURCE},target=/work,readonly",
            "--network",
            "none",
            IMAGE,
        )
        name = commands[args[15:]]
        if mismatch and name == "look_then_take_19-run-40":
            name = "look_then_take_19-run-39"
        output = sample(name)
        return subprocess.CompletedProcess(args, int("[violation]" in output), output)

    with (
        patch.object(containers, "setup_error", return_value=None) as setup,
        patch.object(containers, "container", side_effect=invoke) as run,
    ):
        assert check.main() == int(mismatch)
    setup.assert_called_once_with(IMAGE, "quint")
    assert run.call_count == 20
    assert {call.args[15:] for call in run.call_args_list} == commands.keys()
    captured = capsys.readouterr()
    assert captured.out.count("OK ") == 20 - int(mismatch)
    assert "40 手" in captured.out and "210 場面" in captured.out
    if mismatch:
        assert "NG look_then_take_19" in captured.err
    else:
        assert not captured.err


RUN = check.Case("look_then_take", 1, "run", STOCK)
APALACHE = replace(RUN, method="apalache", steps=4)
TLC = replace(RUN, method="tlc", steps=4)
ONCE = check.Case("take_at_once", 1, "run", None)
ONCE_APALACHE = replace(ONCE, method="apalache")
ONCE_TLC = replace(ONCE, method="tlc", states=3)


@pytest.mark.parametrize(
    ("case", "name", "code"),
    [
        (RUN, "bad_name-run", 1),
        (RUN, "bad_syntax-run", 1),
        (RUN, "bad_type-run", 1),
        (RUN, "nofile-run", 1),
        (TLC, "badinv-tlc", 1),
        (ONCE_APALACHE, "no_rest-apalache", 1),
        (replace(RUN, violation=None), "no_invariant-run", 0),
        (replace(APALACHE, violation=None), "no_invariant-apalache", 0),
        (ONCE_TLC, "no_invariant-tlc", 0),
        (RUN, "look_then_take_1-run", 0),
        (RUN, "look_then_take_1-run", 2),
        (ONCE, "take_at_once_1-run", 1),
        (check.Case("look_then_take", 19, "run", None, limit=39), "look_then_take_19-run", 0),
        (check.Case("look_then_take", 19, "run", None), "look_then_take_19-run-39", 0),
        (replace(TLC, steps=5), "look_then_take_1-tlc", 1),
        (replace(APALACHE, steps=3), "look_then_take_1-apalache", 1),
        (replace(TLC, violation=TOTAL), "look_then_take_1-tlc", 1),
    ],
)
def test_rejects_failed_or_unexpected_result(case: check.Case, name: str, code: int) -> None:
    with pytest.raises(ValueError):
        check.measure(case, code, sample(name))


@pytest.mark.parametrize(
    ("case", "old", "new"),
    [
        (RUN, "[violation]", "[ok]"),
        (RUN, "traces/second).", "traces/second"),
        (RUN, "❌ stock_is_not_negative", ""),
        (APALACHE, "❌ stock_is_not_negative", "❌ cards_add_up"),
        (RUN, "[State 2]", "[State 3]"),
        (RUN, "stock: 1", "stock: 2"),
        (RUN, 'hands: Map("akira" -> 0', 'hands: Map("akira" -> 1'),
        (RUN, 'seen: Map("akira" -> 1', 'seen: Map("akira" -> 0'),
        (RUN, "stock: -1", "stock: 0"),
        (RUN, "::hands:", "::seen:"),
        (RUN, "stock: -1", "stock: -1.0"),
        (TLC, "Invariant q_inv is violated.", "Deadlock reached."),
        (TLC, "State 5:", "State 4:"),
        (TLC, "izumi |-> 1]", "izumi |-> 2]"),
        (ONCE, "[ok]", ""),
        (ONCE, "Checked invariants:", ""),
        (ONCE, ", cards_add_up", ""),
        (ONCE, "stock_is_not_negative, ", ""),
        (ONCE, "out of 10000", "out of 1"),
        (ONCE, "in 10000 trace", "in 9999 trace"),
        (ONCE, "in 10000 trace", "in 10001 trace"),
        (ONCE_APALACHE, "Step 10: picking", "Step 9: picking"),
        (ONCE_APALACHE, "The outcome is: NoError", "The outcome is: Error"),
        (ONCE_APALACHE, "Checking 2 state", "Checking 1 state"),
        (ONCE_TLC, "Model checking completed.", ""),
        (ONCE_TLC, "0 states left", "10 states left"),
        (ONCE_TLC, "3 distinct states", "4 distinct states"),
    ],
)
def test_rejects_damaged_output(case: check.Case, old: str, new: str) -> None:
    output = sample(f"{case.module}-{case.method}")
    assert old in output
    with pytest.raises(ValueError):
        check.measure(case, int(case.violation is not None), output.replace(old, new, 1))


def test_trace_must_start_before_the_first_look() -> None:
    # 残りの 3 手だけでも、番号を振り直すと各手と最後の違反は正しい。
    output = "[State 1]" + sample("look_then_take_1-run").split("[State 1]")[1]
    for number in range(1, 5):
        output = output.replace(f"[State {number}]", f"[State {number - 1}]")
    with pytest.raises(ValueError):
        check.measure(RUN, 1, output)


@pytest.mark.parametrize("index", [0, 3])
def test_rejects_rest_while_someone_can_act(index: int) -> None:
    # 初期状態では山に 1 枚残り、3 手目の後は山が空でもあきらが取る途中。
    intro, *states = re.split(r"\[State \d+\]", sample("look_then_take_1-run"))
    states.insert(index, states[index])
    output = intro + "".join(f"[State {i}]{state}" for i, state in enumerate(states))
    with pytest.raises(ValueError):
        check.measure(RUN, 1, output)


def test_only_the_last_state_may_break_a_promise() -> None:
    case = check.Case("write_back", 1, "run", TOTAL)
    trace, report = sample("write_back_1-run").split("[violation]")
    # 4 手目で合計が 2 枚になった後に、設計が許す rest を 1 手加える。
    extra = "[State 5]" + trace.split("[State 4]")[1]
    with pytest.raises(ValueError):
        check.measure(case, 1, trace + extra + "[violation]" + report)


def test_reported_name_alone_is_not_evidence() -> None:
    trace, report = sample("look_then_take_1-run").split("[violation]")
    with pytest.raises(ValueError):
        check.measure(RUN, 1, trace.split("[State 4]")[0] + "[violation]" + report)
    with pytest.raises(ValueError):
        check.measure(
            replace(RUN, violation=TOTAL), 1, trace + "[violation]" + report.replace(STOCK, TOTAL)
        )


def test_color_does_not_change_the_result() -> None:
    output = sample("look_then_take_1-run")
    colored = output.replace("[violation]", "\x1b[31m[violation]\x1b[0m")
    assert check.measure(RUN, 1, colored) == check.measure(RUN, 1, output)


@pytest.mark.parametrize(
    "message",
    ["Downloading", "Fetching", "error: reached a deadlock", "error: parsing failed", "[ok]"],
)
def test_rejects_contradictory_output(message: str) -> None:
    with pytest.raises(ValueError):
        check.measure(RUN, 1, sample("look_then_take_1-run") + message)


def test_timeout_is_a_failure(capsys: pytest.CaptureFixture[str]) -> None:
    with (
        patch.object(containers, "setup_error", return_value=None),
        patch.object(containers, "run", return_value="時間切れ"),
    ):
        assert check.main() == 1
    assert capsys.readouterr().err.count("NG ") == 20


@pytest.mark.parametrize("design", ["look_then_take", "write_back", "take_at_once"])
def test_quint_design(design: str) -> None:
    separate = design != "take_at_once"
    decrement = "seen.get(person)" if design == "write_back" else "stock"
    look = """
        action look(person) = all {
            seen.get(person) == 0, stock > 0,
            seen' = seen.set(person, stock), stock' = stock, hands' = hands,
        }
    """
    expected = f"""
        module {design} {{
            const CARDS: int
            pure val PEOPLE = Set("akira", "izumi")
            var stock: int
            var hands: str -> int
            {"var seen: str -> int" if separate else ""}
            action init = all {{
                stock' = CARDS, hands' = PEOPLE.mapBy(_ => 0),
                {"seen' = PEOPLE.mapBy(_ => 0)," if separate else ""}
            }}
            {look if separate else ""}
            action take(person) = all {{
                {"seen.get(person)" if separate else "stock"} > 0,
                stock' = {decrement} - 1,
                hands' = hands.setBy(person, cards => cards + 1),
                {"seen' = seen.set(person, 0)," if separate else ""}
            }}
            action rest = all {{
                stock <= 0,
                {"PEOPLE.forall(person => seen.get(person) == 0)," if separate else ""}
                stock' = stock, hands' = hands,
                {"seen' = seen," if separate else ""}
            }}
            action step = {{
                nondet person = PEOPLE.oneOf()
                any {{ {"look(person)," if separate else ""} take(person), rest }}
            }}
            invariant stock_is_not_negative = stock >= 0
            invariant cards_add_up = stock + hands.get("akira") + hands.get("izumi") == CARDS
            observation all_cards_taken = stock == 0
        }}
        module {design}_1 {{ import {design}(CARDS = 1).* }}
        module {design}_19 {{ import {design}(CARDS = 19).* }}
    """
    source = (SOURCE / f"{design}.qnt").read_text(encoding="utf-8")
    code = "\n".join(line.partition("//")[0] for line in source.splitlines())
    assert code.split() == expected.split()
