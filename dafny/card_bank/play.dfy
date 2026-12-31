// 配る、返す、渡すの 3 種類の手は、どれも決まりどおりに手札を変える。何回進めても、枚数の約束が守られる。
include "one_answer.dfy"

const ALL := 19

datatype Table = Table(bank: int, hands: seq<int>)

datatype Move =
  | Roll(due: seq<nat>)
  | PayBack(who: nat, cards: nat)
  | Give(from: nat, to: nat, cards: nat)

predicate Allowed(t: Table, move: Move) {
  match move
  case Roll(due) => |due| == |t.hands|
  case PayBack(who, cards) => who < |t.hands| && cards <= t.hands[who]
  case Give(from, to, cards) =>
    from < |t.hands| && to < |t.hands| && from != to &&
    cards <= t.hands[from]
}

// 1 手で、i 番目の人の手札が増える枚数。減るときはマイナス。
function Gain(t: Table, move: Move, i: nat): int
  requires t.bank >= 0 && Allowed(t, move) && i < |t.hands|
{
  match move
  case Roll(due) => Share(t.bank, due, i)
  case PayBack(who, cards) => if i == who then 0 - cards else 0
  case Give(from, to, cards) =>
    if i == from then 0 - cards else if i == to then cards else 0
}

// 決まりどおりに配るとき、i 番目の人がもらう枚数。
function Share(bank: nat, due: seq<nat>, i: nat): nat
  requires i < |due|
{
  if Sum(due) <= bank then due[i]
  else if OnlyOne(due, i) then bank
  else 0
}

// 1 回配って、手札に足す。
method RollOnce(t: Table, due: seq<nat>) returns (after: Table)
  requires |due| == |t.hands| && t.bank >= 0
  ensures |after.hands| == |t.hands|
  ensures after.bank + Sum(after.hands) == t.bank + Sum(t.hands)
  ensures after.bank >= 0
  ensures forall i :: 0 <= i < |due| ==>
    after.hands[i] == t.hands[i] + Share(t.bank, due, i)
{
  var left, got := Deal(t.bank, due);
  // 1 人だけがもらうとき、ほかの人が 0 枚であることは、合計から導く。
  if Sum(due) > t.bank {
    if who :| OnlyOne(due, who) {
      OthersGetNothing(got, who, t.bank);
    }
  }
  after := Table(left, AddEach(t.hands, got));
}

method Step(t: Table, move: Move) returns (after: Table)
  requires t.bank + Sum(t.hands) == ALL
  requires t.bank >= 0
  requires forall i :: 0 <= i < |t.hands| ==> t.hands[i] >= 0
  requires Allowed(t, move)
  ensures |after.hands| == |t.hands|
  ensures forall i :: 0 <= i < |t.hands| ==>
    after.hands[i] == t.hands[i] + Gain(t, move, i)
  ensures after.bank + Sum(after.hands) == ALL
  ensures after.bank >= 0
  ensures forall i :: 0 <= i < |after.hands| ==> after.hands[i] >= 0
{
  match move
  case Roll(due) =>
    after := RollOnce(t, due);
  case PayBack(who, cards) =>
    after := Table(t.bank + cards, Change(t.hands, who, 0 - cards));
  case Give(from, to, cards) =>
    var hands := Change(t.hands, from, 0 - cards);
    after := Table(t.bank, Change(hands, to, cards));
}

method Play(people: nat, moves: seq<Move>) returns (t: Table)
  ensures t.bank + Sum(t.hands) == ALL
  ensures t.bank >= 0
  ensures forall i :: 0 <= i < |t.hands| ==> t.hands[i] >= 0
{
  t := Table(ALL, Zeros(people));
  for n := 0 to |moves|
    invariant |t.hands| == people
    invariant t.bank + Sum(t.hands) == ALL
    invariant t.bank >= 0
    invariant forall i :: 0 <= i < |t.hands| ==> t.hands[i] >= 0
  {
    if Allowed(t, moves[n]) {
      t := Step(t, moves[n]);
    }
  }
}

function Zeros(people: nat): (xs: seq<int>)
  ensures |xs| == people && Sum(xs) == 0
  ensures forall i :: 0 <= i < people ==> xs[i] == 0
{
  if people == 0 then [] else Zeros(people - 1) + [0]
}

// 1 人の枚数を変えると、合計も同じだけ変わる。
function Change(xs: seq<int>, who: nat, add: int): (ys: seq<int>)
  requires who < |xs|
  ensures ys == xs[who := xs[who] + add]
  ensures Sum(ys) == Sum(xs) + add
{
  var last := |xs| - 1;
  if who == last then xs[..last] + [xs[last] + add]
  else Change(xs[..last], who, add) + [xs[last]]
}

// 人ごとに足すと、合計も 2 つの合計の和になる。
function AddEach(xs: seq<int>, ys: seq<int>): (zs: seq<int>)
  requires |xs| == |ys|
  ensures |zs| == |xs| && Sum(zs) == Sum(xs) + Sum(ys)
  ensures forall i :: 0 <= i < |xs| ==> zs[i] == xs[i] + ys[i]
{
  if |xs| == 0 then []
  else
    var last := |xs| - 1;
    AddEach(xs[..last], ys[..last]) + [xs[last] + ys[last]]
}

method Main() {
  var moves := [Roll([2, 1]), Give(0, 1, 1), PayBack(1, 2),
    Roll([8, 7]), Roll([2, 2]), Roll([4, 0])];
  for n := 0 to |moves| + 1 {
    var t := Play(2, moves[..n]);
    print t.bank, " ", t.hands, "\n";
  }
}
