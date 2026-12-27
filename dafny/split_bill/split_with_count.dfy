// 全額を 1 人に割り当てる実装に、人数分の支払額を返す約束を戻す。
function Sum(xs: seq<nat>): nat {
  if |xs| == 0 then 0
  else Sum(xs[..|xs| - 1]) + xs[|xs| - 1]
}

method Split(total: nat, people: nat)
  returns (pays: seq<nat>)
  requires people > 0
  ensures |pays| == people
  ensures Sum(pays) == total
  ensures forall i, j :: 0 <= i < j < |pays| ==>
    pays[i] >= pays[j]
  ensures forall i, j :: 0 <= i < j < |pays| ==>
    pays[i] <= pays[j] + 1
{
  pays := [total];
}
