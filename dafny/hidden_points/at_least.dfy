// 番の人が、得点札を少なくとも何枚持っているか。引き算の答えは、言いすぎず、言い足りなくもない。
include "scene.dfy"

// 1 人が持てる得点札の上限。
function Cap(p: Player): nat {
  NotBelowZero(Min(p.hidden, WIN - 1 - p.atEnd))
}

function SumCaps(ps: seq<Player>): nat {
  if |ps| == 0 then 0
  else
    var last := |ps| - 1;
    SumCaps(ps[..last]) + Cap(ps[last])
}

function AtLeast(s: Scene): nat {
  NotBelowZero(ALL - s.deck - SumCaps(s.others))
}

// 言いすぎない。どの分かれ方でも、番の人の得点札は「少なくとも」以上。
lemma NeverTooMuch(s: Scene, w: World)
  requires Possible(s, w)
  ensures w.mine >= AtLeast(s)
{
  WithinCaps(s.others, w.held);
}

// 言い足りなくもない。ちょうど「少なくとも」の枚数になる分かれ方もある。
lemma NeverTooLittle(s: Scene, w: World) returns (least: World)
  requires Possible(s, w)
  ensures least.mine == AtLeast(s)
  ensures Possible(s, least)
{
  NeverTooMuch(s, w);
  var rest := NotBelowZero(ALL - AtLeast(s));
  var inDeck := Min(rest, s.deck);
  least := World(Fill(s.others, rest - inDeck), inDeck, AtLeast(s));
  assert forall i :: 0 <= i < |s.others| ==> Fits(s.others[i], w.held[i]);
}

lemma WithinCaps(ps: seq<Player>, held: seq<nat>)
  requires |ps| == |held|
  requires forall i :: 0 <= i < |ps| ==> Fits(ps[i], held[i])
  ensures Sum(held) <= SumCaps(ps)
{
  if |ps| > 0 {
    WithinCaps(ps[..|ps| - 1], held[..|ps| - 1]);
  }
}

// rest 枚を、1 人ずつ上限まで持たせていく。
function Fill(ps: seq<Player>, rest: nat): (held: seq<nat>)
  ensures |held| == |ps|
  ensures forall i :: 0 <= i < |ps| ==> held[i] <= Cap(ps[i])
  ensures Sum(held) == Min(rest, SumCaps(ps))
{
  if |ps| == 0 then []
  else
    var last := |ps| - 1;
    var cards := Min(rest, Cap(ps[last]));
    Fill(ps[..last], rest - cards) + [cards]
}
