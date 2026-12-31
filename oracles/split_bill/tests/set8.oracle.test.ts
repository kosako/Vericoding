// 組 8: 組 2 に「例外を投げずに並びを返す」を加え、投げた例外も記録する。
import { oracleProperty, violation } from '@tanstack/oracles'
import { splitBill } from '../src/splitBill.js'
import { EXAMPLES, RULES, judge, label, lawOf } from './shared.js'

const RETURNS = '例外を投げずに並びを返す'
const law = lawOf(RULES)

oracleProperty({
  id: 'set8',
  law: { ...law, statement: `${RETURNS}、${law.statement}` },
  owns: ['src/splitBill.ts#splitBill'],
  histories: EXAMPLES,
  label,
  model: () => undefined,
  driver: (bill, observe) => {
    let shares: number[]
    try {
      shares = splitBill(bill.total, bill.people)
    } catch (error) {
      observe('threw', String(error))
      return
    }
    observe('shares', shares)
  },
  check: (bill, seen) => {
    const { checkpoint, value } = seen[0] ?? { checkpoint: 'nothing', value: undefined }
    return Array.isArray(value)
      ? judge(RULES, bill, value)
      : violation(checkpoint, `「${RETURNS}」が破れた`, RETURNS)
  },
})
