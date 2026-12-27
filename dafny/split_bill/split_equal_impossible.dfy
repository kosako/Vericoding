// 100 円を 3 人で同額ずつ払えると仮定し、矛盾を導く。
function Sum(xs: seq<nat>): nat {
  if |xs| == 0 then 0
  else Sum(xs[..|xs| - 1]) + xs[|xs| - 1]
}

lemma NoAnswer(pays: seq<nat>)
  requires |pays| == 3
  requires Sum(pays) == 100
  requires forall i, j :: 0 <= i < j < |pays| ==>
    pays[i] == pays[j]
  ensures false
{
  assert Sum(pays[..1]) == pays[0];
  assert pays[..2][..1] == pays[..1];
  assert Sum(pays[..2]) == pays[0] + pays[1];
  assert Sum(pays) == 3 * pays[0];
}
