// src/vericoding/split_bill/correct.py を、1 行ずつ TypeScript に書き換えたもの。
// 書き方を変えると、道具が作る壊し方の数も変わる。
export function splitBill(total: number, people: number): number[] {
  const base = Math.floor(total / people)
  const remainder = total % people
  return [
    ...new Array<number>(remainder).fill(base + 1),
    ...new Array<number>(people - remainder).fill(base),
  ]
}
