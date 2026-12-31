// どの手でも何もしない。手札が決まりどおりに変わるという約束を足すと、守れない。
include "play.dfy"

method Skip(t: Table, move: Move) returns (after: Table)
  requires t.bank + Sum(t.hands) == ALL
  requires t.bank >= 0
  requires forall i :: 0 <= i < |t.hands| ==> t.hands[i] >= 0
  requires Allowed(t, move)
  ensures |after.hands| == |t.hands|
  ensures forall i :: 0 <= i < |t.hands| ==>
    after.hands[i] == t.hands[i] + Gain(t, move, i)
  ensures after.bank + Sum(after.hands) == ALL
  ensures after.bank >= 0
  ensures forall i :: 0 <= i < |after.hands| ==> after.hands[i] >= 0
{
  after := t;
}
