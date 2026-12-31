// 組 7: 別のやり方で作った手本と、支払いの並びを丸ごと比べる。
import { differs, oracleProperty, pass } from '@tanstack/oracles'
import { splitBill } from '../src/splitBill.js'
import { EXAMPLES, label } from './shared.js'
import type { Bill } from './shared.js'

/** 先頭の人から順に、1 円ずつ、合計の金額が無くなるまで配る。割り算は使わない。 */
function dealOneYenAtATime({ total, people }: Bill): number[] {
  const shares = new Array<number>(people).fill(0)
  for (let yen = 0; yen < total; yen++) {
    const person = yen % people
    shares[person] = (shares[person] ?? 0) + 1
  }
  return shares
}

oracleProperty({
  id: 'set7',
  law: {
    statement: '先頭の人から順に 1 円ずつ配ったときと、同じ支払いになる',
    authority: 'src/vericoding/split_bill/properties.py',
    limits: 'この組の入力でだけ調べる。',
  },
  owns: ['src/splitBill.ts#splitBill'],
  histories: EXAMPLES,
  label,
  model: dealOneYenAtATime,
  driver: (bill, observe) => observe('shares', splitBill(bill.total, bill.people)),
  check: (_, seen, expected) =>
    differs('shares', '手本と同じ', seen[0]?.value, expected) ?? pass,
})
