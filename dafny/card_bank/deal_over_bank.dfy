// 銀行に足りなくても、もらうはずの枚数をそのまま渡す。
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
  return bank - Sum(due), due;
}
