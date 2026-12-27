// 人数が正という事前条件を削る。
method Divide(total: nat, people: nat)
  returns (share: nat, rest: nat)
  ensures total == share * people + rest
  ensures rest < people
{
  share := total / people;
  rest := total % people;
}
