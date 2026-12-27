// 合計を人数で割り、1 人分と人数未満の余りを返す。
method Divide(total: nat, people: nat)
  returns (share: nat, rest: nat)
  requires people > 0
  ensures total == share * people + rest
  ensures rest < people
{
  share := total / people;
  rest := total % people;
}

method Main() {
  var share, rest := Divide(100, 3);
  print "1 人分 ", share, " 円、余り ", rest, " 円\n";
}
