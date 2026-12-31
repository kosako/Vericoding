// 配り方を決める約束が無いと、もらう枚数が 1 通りに決まらない。
include "deal_two_promises.dfy"

// 0 以上の数の並びでは、どの 2 つを選んでも、足すと合計以下になる。
lemma PairAtMostSum(xs: seq<int>, i: nat, j: nat)
  requires i < j < |xs|
  requires forall k :: 0 <= k < |xs| ==> xs[k] >= 0
  ensures xs[i] + xs[j] <= Sum(xs)
{
  var most := xs[..|xs| - 1];
  if j < |xs| - 1 {
    PairAtMostSum(most, i, j);
  } else {
    OneAtMostSum(most, i);
  }
}

lemma OneAtMostSum(xs: seq<int>, i: nat)
  requires i < |xs|
  requires forall k :: 0 <= k < |xs| ==> xs[k] >= 0
  ensures 0 <= xs[i] <= Sum(xs)
{
  var most := xs[..|xs| - 1];
  if i < |xs| - 1 {
    OneAtMostSum(most, i);
  } else if |most| > 0 {
    OneAtMostSum(most, 0);
  }
}

// 1 人が bank 枚もらい、合計も bank 枚以下なら、ほかの人は 0 枚。
lemma OthersGetNothing(got: seq<int>, who: nat, bank: int)
  requires who < |got| && got[who] == bank && Sum(got) <= bank
  requires forall k :: 0 <= k < |got| ==> got[k] >= 0
  ensures forall i :: 0 <= i < |got| && i != who ==> got[i] == 0
{
  forall i | 0 <= i < |got| && i != who
    ensures got[i] == 0
  {
    if i < who { PairAtMostSum(got, i, who); }
    else { PairAtMostSum(got, who, i); }
  }
}

method Twice(bank: nat, due: seq<nat>)
  returns (a: seq<int>, b: seq<int>)
  ensures a == b
{
  var left1, got1 := Deal(bank, due);
  var left2, got2 := Deal(bank, due);
  return got1, got2;
}
