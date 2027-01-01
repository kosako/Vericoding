// scene.dfy の決まりを、番を終えた時の点でなく、今の点で書き間違えたもの。
const ALL: nat := 5
const WIN: nat := 10

// 自分の番を終えた時の点と、今の点は、違うことがある。どちらも、伏せた札の点を含まない。
datatype Player = Player(atEnd: nat, now: nat, hidden: nat)

// others は、番の人のほかの全員。mine は、番の人の伏せた札の枚数。
datatype Scene = Scene(others: seq<Player>, deck: nat, mine: nat)

// 得点札が、ほかの人、山、番の人に何枚ずつあるか。
datatype World = World(held: seq<nat>, inDeck: nat, mine: nat)

// まだ勝っていないので、今の点は 10 点に届いていない、と思い込んでいる。
predicate Fits(p: Player, held: nat) {
  held <= p.hidden && p.now + held < WIN
}

predicate Possible(s: Scene, w: World) {
  |w.held| == |s.others| &&
  (forall i :: 0 <= i < |w.held| ==> Fits(s.others[i], w.held[i])) &&
  w.inDeck <= s.deck &&
  w.mine <= s.mine &&
  Sum(w.held) + w.inDeck + w.mine == ALL
}

function Sum(xs: seq<nat>): nat {
  if |xs| == 0 then 0
  else
    var last := |xs| - 1;
    Sum(xs[..last]) + xs[last]
}

function Min(a: int, b: int): int {
  if a <= b then a else b
}

function NotBelowZero(a: int): nat {
  if a < 0 then 0 else a
}
