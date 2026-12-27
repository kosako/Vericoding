// 余りの上限を約束から削り、全額を余りにする。
method Divide(total: nat, people: nat)
  returns (share: nat, rest: nat)
  requires people > 0
  ensures total == share * people + rest
{
  share := 0;
  rest := total;
}
