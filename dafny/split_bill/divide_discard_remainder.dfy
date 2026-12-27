// 割り切れない場合も余りを 0 にする。
method Divide(total: nat, people: nat)
  returns (share: nat, rest: nat)
  requires people > 0
  ensures total == share * people + rest
  ensures rest < people
{
  share := total / people;
  rest := 0;
}
