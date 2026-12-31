// 組 1: 割り切れる例 1 つで、4 つの約束を調べる。
import { oracleProperty } from '@tanstack/oracles'
import { splitBill } from '../src/splitBill.js'
import { RULES, judge, label, lawOf } from './shared.js'
import type { Bill } from './shared.js'

oracleProperty({
  id: 'set1',
  law: lawOf(RULES),
  owns: ['src/splitBill.ts#splitBill'],
  histories: [{ total: 99, people: 3 }] as ReadonlyArray<Bill>,
  label,
  model: () => undefined,
  driver: (bill, observe) => observe('shares', splitBill(bill.total, bill.people)),
  check: (bill, seen) => judge(RULES, bill, seen[0]?.value as number[]),
})
