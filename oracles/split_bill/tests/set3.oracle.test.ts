// 組 3: 1〜10 人の乱数 100 通り (種 0) で、4 つの約束を調べる。
import fc from 'fast-check'
import { oracleProperty } from '@tanstack/oracles'
import { splitBill } from '../src/splitBill.js'
import { RULES, judge, lawOf } from './shared.js'

oracleProperty({
  id: 'set3',
  law: lawOf(RULES),
  owns: ['src/splitBill.ts#splitBill'],
  histories: {
    arbitrary: fc.record({
      total: fc.integer({ min: 0, max: 10_000 }),
      people: fc.integer({ min: 1, max: 10 }),
    }),
    runs: 100,
    fixedSeeds: [0],
  },
  model: () => undefined,
  driver: (bill, observe) => observe('shares', splitBill(bill.total, bill.people)),
  check: (bill, seen) => judge(RULES, bill, seen[0]?.value as number[]),
})
