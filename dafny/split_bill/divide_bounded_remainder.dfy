// 全額を余りにする実装に、余りは人数未満という約束を戻す。
method Divide(total: nat, people: nat)
  returns (share: nat, rest: nat)
  requires people > 0
  ensures total == share * people + rest
  ensures rest < people
{
  share := 0;
  rest := total;
}
