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
    // NaN が返ると、人数として undefined を記録する。
    // 合計の計算で例外が起きても、道具は記録した値で人数の違反を判定する。
    observe('people', shares.length)
    observe('total', sum(shares))
  },
  check: (bill, seen) =>
    differs('people', '人数分ある', seen[0]?.value, bill.people) ??
    differs('total', '足すと合計', seen[1]?.value, bill.total) ??
    pass,
})
