// 組 5: 例 5 つで、約束を「人数分ある」「足すと合計」の 2 つだけにする。
import { oracleProperty } from '@tanstack/oracles'
import { splitBill } from '../src/splitBill.js'
import { EXAMPLES, TWO_RULES, judge, label, lawOf } from './shared.js'

oracleProperty({
  id: 'set5',
  law: lawOf(TWO_RULES),
  owns: ['src/splitBill.ts#splitBill'],
  histories: EXAMPLES,
  label,
  model: () => undefined,
  driver: (bill, observe) => observe('shares', splitBill(bill.total, bill.people)),
  check: (bill, seen) => judge(TWO_RULES, bill, seen[0]?.value as number[]),
})
