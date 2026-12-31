// 組 2: 例 5 つで、4 つの約束を調べる。
import { oracleProperty } from '@tanstack/oracles'
import { splitBill } from '../src/splitBill.js'
import { EXAMPLES, RULES, judge, label, lawOf } from './shared.js'

oracleProperty({
  id: 'set2',
  law: lawOf(RULES),
  owns: ['src/splitBill.ts#splitBill'],
  histories: EXAMPLES,
  label,
  model: () => undefined,
  driver: (bill, observe) => observe('shares', splitBill(bill.total, bill.people)),
  check: (bill, seen) => judge(RULES, bill, seen[0]?.value as number[]),
})
