"""割り勘、カード、伏せた札の各例について、Dafny が検査した結果を実測値と照合する。"""

import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from vericoding import containers

EXAMPLES = Path(__file__).resolve().parents[2] / "dafny"
IMAGE = "vericoding-dafny:4.11.0"
ISOLATE = ("--isolate-assertions", "--verification-time-limit", "10")


@dataclass(frozen=True)
class Expectation:
    fails_at: str | None = None
    args: tuple[str, ...] = ()


DIVISION = "share := total / people;"
PAIR = "ensures forall i, j :: 0 <= i < j < |pays| ==> "
EXPECTED = {
    "split_bill/divide.dfy": Expectation(),
    "split_bill/divide_discard_remainder.dfy": Expectation(
        "ensures total == share * people + rest"
    ),
    "split_bill/divide_allow_zero_people.dfy": Expectation(DIVISION),
    "split_bill/divide_unbounded_remainder.dfy": Expectation(),
    "split_bill/divide_bounded_remainder.dfy": Expectation("ensures rest < people"),
    "split_bill/split.dfy": Expectation(),
    "split_bill/split_first_takes_all.dfy": Expectation(PAIR + "pays[i] <= pays[j] + 1"),
    "split_bill/split_without_sum_invariant.dfy": Expectation("ensures Sum(pays) == total"),
    "split_bill/split_all_equal.dfy": Expectation(PAIR + "pays[i] == pays[j]", ISOLATE),
    "split_bill/split_equal_impossible.dfy": Expectation(),
    "split_bill/split_equal_when_divisible.dfy": Expectation(),
    "split_bill/split_without_count.dfy": Expectation(),
    "split_bill/split_with_count.dfy": Expectation("ensures |pays| == people"),
    "split_bill/split_everyone_pays.dfy": Expectation(
        "ensures forall i :: 0 <= i < |pays| ==> pays[i] >= 1", ISOLATE
    ),
    "split_bill/split_enough_money.dfy": Expectation(),
    "split_bill/split_from_last.dfy": Expectation(),
    "split_bill/split_capped.dfy": Expectation("ensures |pays| == people"),
    "card_bank/deal.dfy": Expectation(),
    "card_bank/deal_over_bank.dfy": Expectation("ensures left >= 0"),
    "card_bank/deal_first_come.dfy": Expectation("forall i :: 0 <= i < |got| ==> got[i] == 0"),
    "card_bank/deal_no_exception.dfy": Expectation(
        "forall i :: OnlyOne(due, i) ==> got[i] == bank"
    ),
    "card_bank/deal_two_promises.dfy": Expectation(),
    "card_bank/deal_missing_promise.dfy": Expectation(),
    "card_bank/one_answer.dfy": Expectation(),
    "card_bank/one_answer_two_promises.dfy": Expectation("ensures a == b"),
    "card_bank/play.dfy": Expectation(),
    "card_bank/play_skip.dfy": Expectation(),
    "card_bank/play_skip_with_move.dfy": Expectation(
        "ensures forall i :: 0 <= i < |t.hands| ==> after.hands[i] == t.hands[i] + Gain(t, move, i)"
    ),
    "card_bank/play_give_too_much.dfy": Expectation(
        "ensures forall i :: 0 <= i < |after.hands| ==> after.hands[i] >= 0"
    ),
    "card_bank/play_missing_promise.dfy": Expectation("ensures after.bank >= 0"),
    "card_bank/play_take.dfy": Expectation(),
    "card_bank/play_take_unchecked.dfy": Expectation("ensures after.bank >= 0"),
    "hidden_points/scene.dfy": Expectation(),
    "hidden_points/scene_now.dfy": Expectation(),
    "hidden_points/at_least.dfy": Expectation(),
    "hidden_points/at_least_examples.dfy": Expectation(),
    "hidden_points/at_least_zero.dfy": Expectation("ensures Possible(s, least)"),
    "hidden_points/at_least_ignore_hidden.dfy": Expectation("ensures Possible(s, least)"),
    "hidden_points/at_least_ignore_deck.dfy": Expectation("ensures w.mine >= AtLeast(s)"),
    "hidden_points/at_least_off_by_one.dfy": Expectation("ensures Possible(s, least)"),
    "hidden_points/at_least_now.dfy": Expectation("ensures Sum(held) <= SumCaps(ps)"),
    "hidden_points/at_least_both_now.dfy": Expectation(),
    "hidden_points/player_view.dfy": Expectation(),
    "hidden_points/player_view_both_now.dfy": Expectation(),
}

SUMMARY = "Dafny program verifier finished with "
POSTCONDITION = "Error: a postcondition could not be proved on this return path"
RELATED = "Related location: this is the postcondition that could not be proved"
NESTED = (
    r"(?:/work/)?[\w.-]+\.dfy\([1-9]\d*,\d+\): "
    r"Related location: this proposition could not be proved"
)
ZERO = "Error: possible division by zero"


def matches(path: Path, expected: Expectation, returncode: int, output: str) -> bool:
    lines = output.splitlines()
    summaries = [line.removeprefix(SUMMARY) for line in lines if line.startswith(SUMMARY)]
    if len(summaries) != 1:
        return False

    diagnostics = [line for line in lines if "Error:" in line or "Related location:" in line]
    if expected.fails_at is None:
        return (
            returncode == 0
            and not diagnostics
            and re.fullmatch(r"[1-9]\d* verified, 0 errors", summaries[0]) is not None
        )

    if returncode != 4 or not re.fullmatch(r"\d+ verified, 1 error", summaries[0]):
        return False

    # 事後条件では Error は戻り位置を、Related location が約束を指す。
    location = rf"(?:/work/)?{re.escape(path.name)}\(([1-9]\d*),\d+\): "
    if expected.fails_at == DIVISION:
        message = ZERO
        if len(diagnostics) != 1:
            return False
    else:
        message = RELATED
        # 約束が predicate のとき、Dafny は中で崩れた条件も示す。判定には外側の約束だけを使う。
        diagnostics = [line for line in diagnostics if not re.fullmatch(NESTED, line)]
        if len(diagnostics) != 2 or not re.fullmatch(location + POSTCONDITION, diagnostics[0]):
            return False
    match = re.fullmatch(location + message, diagnostics[-1])
    if not match:
        return False

    source = path.read_text(encoding="utf-8").splitlines()
    line_number = int(match[1])
    if line_number > len(source):
        return False
    # 同じ forall で始まる並び順と金額差の約束を、含意の右辺まで読んで区別する。
    statement = source[line_number - 1].strip()
    if statement.endswith("==>") and line_number < len(source):
        statement += " " + source[line_number].strip()
    return statement == expected.fails_at


def verify(filename: str) -> str | None:
    expected = EXPECTED[filename]
    path = EXAMPLES / filename
    result = containers.run(IMAGE, path.parent, "verify", *expected.args, path.name)
    if isinstance(result, str):
        return result
    if matches(path, expected, result.returncode, result.stdout):
        return None
    target = expected.fails_at or "検査に通る"
    return f"期待は「{target}」。終了コード {result.returncode}\n{result.stdout.strip()}"


def main() -> int:
    files = {str(p.relative_to(EXAMPLES)) for p in EXAMPLES.rglob("*.dfy") if p.is_file()}
    if files != EXPECTED.keys():
        for name in sorted(files - EXPECTED.keys()):
            print(f"期待の一覧にありません。{name}", file=sys.stderr)
        for name in sorted(EXPECTED.keys() - files):
            print(f"ファイルがありません。{name}", file=sys.stderr)
        return 1

    error = containers.setup_error(IMAGE, "dafny")
    if error:
        print(error, file=sys.stderr)
        return 1

    failed = False
    with ThreadPoolExecutor(max_workers=containers.MAX_WORKERS) as pool:
        jobs = {filename: pool.submit(verify, filename) for filename in EXPECTED}
        for filename, job in jobs.items():
            try:
                reason = job.result()
            except (OSError, subprocess.TimeoutExpired) as exc:
                reason = str(exc)
            if reason is None:
                print(f"OK {filename}")
            else:
                failed = True
                print(f"NG {filename} {reason}", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
