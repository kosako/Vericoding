// 人数が 20 人を超えても、割り当てを 20 人で打ち切る。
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
  var share := total / people;
  var rest := total % people;
  var left := total;
  pays := [];
  var count := if people > 20 then 20 else people;
  for n := 0 to count
    invariant |pays| == n
    invariant Sum(pays) + left == total
    invariant left == share * (people - n)
      + if n < rest then rest - n else 0
    invariant forall k :: 0 <= k < n ==>
      pays[k] == if k < rest then share + 1 else share
  {
    var pay := if n < rest then share + 1 else share;
    pays := pays + [pay];
    left := left - pay;
  }
}
