// 具体的な場面で、引き算の答えと、あり得る分かれ方が本当にあることを確かめる。
include "at_least.dfy"

function Three(a: Player, b: Player, c: Player, deck: nat, mine: nat): Scene {
  Scene([a, b, c], deck, mine)
}

lemma CapsOfThree(a: Player, b: Player, c: Player)
  ensures SumCaps([a, b, c]) == Cap(a) + Cap(b) + Cap(c)
{
  assert [a, b, c][..2] == [a, b];
  assert [a, b][..1] == [a];
  assert SumCaps([a]) == Cap(a);
}

lemma SumOfThree(x: nat, y: nat, z: nat)
  ensures Sum([x, y, z]) == x + y + z
{
  assert [x, y, z][..2] == [x, y];
  assert [x, y][..1] == [x];
  assert Sum([x]) == x;
}

// 7 点と 4 枚、8 点と 3 枚、4 点と 0 枚。山は空。番の人は、少なくとも 2 枚。
lemma TwoForSure()
  ensures var s := Three(Player(7, 7, 4), Player(8, 8, 3), Player(4, 4, 0), 0, 3);
          AtLeast(s) == 2 && Possible(s, World([2, 1, 0], 0, 2))
{
  CapsOfThree(Player(7, 7, 4), Player(8, 8, 3), Player(4, 4, 0));
  SumOfThree(2, 1, 0);
}

// 1 人目が 6 点なら、番の人が 1 枚だけの分かれ方もある。
lemma OnlyOneForSure()
  ensures var s := Three(Player(6, 6, 4), Player(8, 8, 3), Player(4, 4, 0), 0, 3);
          AtLeast(s) == 1 && Possible(s, World([3, 1, 0], 0, 1))
{
  CapsOfThree(Player(6, 6, 4), Player(8, 8, 3), Player(4, 4, 0));
  SumOfThree(3, 1, 0);
}

// 5 点で番を終えた後、ほかの人の番に 7 点になった。番の人が 0 枚の分かれ方もある。
lemma PointsMovedLater()
  ensures var s := Three(Player(5, 7, 5), Player(4, 4, 0), Player(4, 4, 0), 1, 3);
          AtLeast(s) == 0 && Possible(s, World([4, 0, 0], 1, 0))
{
  CapsOfThree(Player(5, 7, 5), Player(4, 4, 0), Player(4, 4, 0));
  SumOfThree(4, 0, 0);
}
