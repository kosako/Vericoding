// 遊んでいる人の目でも、約束とコードの両方が今の点を使うと、検査に通る。
include "at_least_both_now.dfy"

// who 番目の人は、自分の得点札が own 枚だと知っている。
predicate PossibleFor(s: Scene, who: nat, own: nat, w: World) {
  who < |s.others| && Possible(s, w) && w.held[who] == own
}

function SumCapsFor(ps: seq<Player>, who: nat, own: nat): nat {
  if |ps| == 0 then 0
  else
    var last := |ps| - 1;
    SumCapsFor(ps[..last], who, own) + (if last == who then own else Cap(ps[last]))
}

function AtLeastFor(s: Scene, who: nat, own: nat): nat {
  NotBelowZero(ALL - s.deck - SumCapsFor(s.others, who, own))
}

lemma NeverTooMuchFor(s: Scene, who: nat, own: nat, w: World)
  requires PossibleFor(s, who, own, w)
  ensures w.mine >= AtLeastFor(s, who, own)
{
  WithinCapsFor(s.others, who, own, w.held);
}

lemma NeverTooLittleFor(s: Scene, who: nat, own: nat, w: World) returns (least: World)
  requires PossibleFor(s, who, own, w)
  ensures least.mine == AtLeastFor(s, who, own)
  ensures PossibleFor(s, who, own, least)
{
  NeverTooMuchFor(s, who, own, w);
  WithinCapsFor(s.others, who, own, w.held);
  var rest := ALL - AtLeastFor(s, who, own) - own;
  var inDeck := Min(rest, s.deck);
  least := World(FillFor(s.others, who, own, rest - inDeck), inDeck, AtLeastFor(s, who, own));
  assert forall i :: 0 <= i < |s.others| ==> Fits(s.others[i], w.held[i]);
}

// 見ているだけの人が言い切れることは、遊んでいる人も言い切れる。
lemma PlayerKnowsMore(s: Scene, who: nat, own: nat, w: World)
  requires PossibleFor(s, who, own, w)
  ensures AtLeastFor(s, who, own) >= AtLeast(s)
{
  WithinCapsFor(s.others, who, own, w.held);
}

lemma WithinCapsFor(ps: seq<Player>, who: nat, own: nat, held: seq<nat>)
  requires |ps| == |held|
  requires forall i :: 0 <= i < |ps| ==> Fits(ps[i], held[i])
  requires who < |ps| ==> held[who] == own
  ensures Sum(held) <= SumCapsFor(ps, who, own) <= SumCaps(ps)
  ensures who < |ps| ==> own <= Sum(held)
{
  if |ps| > 0 {
    WithinCapsFor(ps[..|ps| - 1], who, own, held[..|ps| - 1]);
  }
}

// who 番目の人には own 枚、ほかの人には 1 人ずつ上限まで、合わせて rest 枚を持たせる。
function FillFor(ps: seq<Player>, who: nat, own: nat, rest: nat): (held: seq<nat>)
  ensures |held| == |ps|
  ensures forall i :: 0 <= i < |ps| ==> held[i] <= if i == who then own else Cap(ps[i])
  ensures who < |ps| ==> held[who] == own && own <= SumCapsFor(ps, who, own)
  ensures Sum(held) ==
          if who < |ps| then own + Min(rest, SumCapsFor(ps, who, own) - own)
          else Min(rest, SumCapsFor(ps, who, own))
{
  if |ps| == 0 then []
  else
    var last := |ps| - 1;
    if last == who then FillFor(ps[..last], who, own, rest) + [own]
    else
      var cards := Min(rest, Cap(ps[last]));
      FillFor(ps[..last], who, own, rest - cards) + [cards]
}
