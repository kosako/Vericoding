// 並び順の約束を削り、余りが出たら末尾の人から 1 円ずつ多く払う。どの 2 人の差も 1 円以内とする。
function Sum(xs: seq<nat>): nat {
  if |xs| == 0 then 0
  else Sum(xs[..|xs| - 1]) + xs[|xs| - 1]
}

method Split(total: nat, people: nat)
  returns (pays: seq<nat>)
  requires people > 0
  ensures |pays| == people
  ensures Sum(pays) == total
  ensures forall i, j :: 0 <= i < |pays| && 0 <= j < |pays| ==>
    pays[i] <= pays[j] + 1
{
  var share := total / people;
  var rest := total % people;
  var left := total;
  pays := [];
  for n := 0 to people
    invariant |pays| == n
    invariant Sum(pays) + left == total
    invariant left == share * (people - n)
      + if n < people - rest then rest else people - n
    invariant forall k :: 0 <= k < n ==>
      pays[k] == if k < people - rest then share else share + 1
  {
    var pay := if n < people - rest then share else share + 1;
    pays := pays + [pay];
    left := left - pay;
  }
}
