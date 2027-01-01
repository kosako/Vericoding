// コードだけが、番を終えた時の点でなく、今の点を使う。言いすぎることも、言い足りないこともある。
// 最初の約束で止まるので、2 つ目の約束は省いた。
include "scene.dfy"

// 1 人が持てる得点札の上限。
function Cap(p: Player): nat {
  NotBelowZero(Min(p.hidden, WIN - 1 - p.now))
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

lemma WithinCaps(ps: seq<Player>, held: seq<nat>)
  requires |ps| == |held|
  requires forall i :: 0 <= i < |ps| ==> Fits(ps[i], held[i])
  ensures Sum(held) <= SumCaps(ps)
{
  if |ps| > 0 {
    WithinCaps(ps[..|ps| - 1], held[..|ps| - 1]);
  }
}
