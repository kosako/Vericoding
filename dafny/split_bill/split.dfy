// 余りが出たら、先頭の人から 1 円ずつ多く払う。支払額を降順に並べる。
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

method Main() {
  var a := Split(100, 3);
  var b := Split(101, 3);
  var c := Split(109, 10);
  var d := Split(2, 5);
  var e := Split(0, 3);
  print a, "\n", b, "\n", c, "\n", d, "\n", e, "\n";
}
