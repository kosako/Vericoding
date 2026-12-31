// 全員分あれば渡し、足りなければ誰にも渡さない。困るのが 1 人だけなら、残りを全部その人に渡す。
function Sum(xs: seq<int>): int {
  if |xs| == 0 then 0
  else Sum(xs[..|xs| - 1]) + xs[|xs| - 1]
}

predicate OnlyOne(due: seq<nat>, who: int) {
  0 <= who < |due| && due[who] > 0 &&
  forall i :: 0 <= i < |due| && i != who ==> due[i] == 0
}

method Deal(bank: nat, due: seq<nat>)
  returns (left: int, got: seq<int>)
  ensures |got| == |due|
  ensures left + Sum(got) == bank
  ensures left >= 0
  ensures forall i :: 0 <= i < |got| ==> got[i] >= 0
  ensures Sum(due) <= bank ==> got == due
  ensures Sum(due) > bank ==>
    forall i :: OnlyOne(due, i) ==> got[i] == bank
  ensures Sum(due) > bank && (forall i :: !OnlyOne(due, i)) ==>
    forall i :: 0 <= i < |got| ==> got[i] == 0
{
  if Sum(due) <= bank {
    return bank - Sum(due), due;
  }
  var alone := exists i :: 0 <= i < |due| && OnlyOne(due, i);
  left := bank;
  got := [];
  for n := 0 to |due|
    invariant |got| == n
    invariant left + Sum(got) == bank
    invariant left >= 0
    invariant (forall i :: 0 <= i < n ==> due[i] == 0) ==> left == bank
    invariant forall i :: 0 <= i < n ==>
      got[i] == if alone && due[i] > 0 then bank else 0
  {
    var pay := if alone && due[n] > 0 then left else 0;
    left := left - pay;
    got := got + [pay];
  }
}
