// 組 6: 約束は組 5 と同じ 2 つ。支払いの並びを記録せず、人数と合計だけを記録する。
import { differs, oracleProperty, pass } from '@tanstack/oracles'
import { splitBill } from '../src/splitBill.js'
import { EXAMPLES, TWO_RULES, label, lawOf, sum } from './shared.js'

oracleProperty({
  id: 'set6',
  law: lawOf(TWO_RULES),
  owns: ['src/splitBill.ts#splitBill'],
  histories: EXAMPLES,
  label,
  model: () => undefined,
  driver: (bill, observe) => {
    const shares = splitBill(bill.total, bill.people)
    // 並びでない値が返ると合計の計算で止まるが、道具は先に記録した人数で判定する。
    observe('people', shares.length)
    observe('total', sum(shares))
  },
  check: (bill, seen) =>
    differs('people', '人数分ある', seen[0]?.value, bill.people) ??
    differs('total', '足すと合計', seen[1]?.value, bill.total) ??
    pass,
})
