// 全員が 1 円以上払う版に、合計が人数以上という事前条件を加える。
function Sum(xs: seq<nat>): nat {
  if |xs| == 0 then 0
  else Sum(xs[..|xs| - 1]) + xs[|xs| - 1]
}

method Split(total: nat, people: nat)
  returns (pays: seq<nat>)
  requires people > 0
  requires total >= people
  ensures |pays| == people
  ensures Sum(pays) == total
  ensures forall i, j :: 0 <= i < j < |pays| ==>
    pays[i] >= pays[j]
  ensures forall i, j :: 0 <= i < j < |pays| ==>
    pays[i] <= pays[j] + 1
  ensures forall i :: 0 <= i < |pays| ==>
    pays[i] >= 1
{
  var share := total / people;
  var rest := total % people;
  var left := total;
  pays := [];
  for n := 0 to people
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
