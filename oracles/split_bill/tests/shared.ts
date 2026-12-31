// 組どうしで共有する入力と約束。中身は、src/vericoding/split_bill/ の
// compare.py の EXAMPLES と、properties.py の 4 つの約束に合わせている。
import { pass, violation } from '@tanstack/oracles'
import type { OracleLaw, Verdict } from '@tanstack/oracles'

export interface Bill {
  total: number
  people: number
}

export interface Rule {
  name: string
  holds: (bill: Bill, shares: ReadonlyArray<number>) => boolean
}

export const EXAMPLES: ReadonlyArray<Bill> = [
  { total: 100, people: 3 },
  { total: 99, people: 3 },
  { total: 101, people: 3 },
  { total: 2, people: 5 },
  { total: 1000, people: 4 },
]

export const label = ({ total, people }: Bill): string => `${total} 円を ${people} 人`

export const sum = (shares: ReadonlyArray<number>): number =>
  shares.reduce((paid, share) => paid + share, 0)

export const RULES: ReadonlyArray<Rule> = [
  { name: '人数分ある', holds: (bill, shares) => shares.length === bill.people },
  { name: '足すと合計', holds: (bill, shares) => sum(shares) === bill.total },
  {
    name: '差は最大 1 円',
    holds: (_, shares) => Math.max(...shares) - Math.min(...shares) <= 1,
  },
  {
    name: '前の人は後ろの人より少なく払わない',
    holds: (_, shares) =>
      shares.slice(1).every((later, index) => (shares[index] ?? NaN) >= later),
  },
]

export const TWO_RULES = RULES.slice(0, 2)

/** 並び順に調べ、最初に破れた約束を返す。 */
export function judge(
  rules: ReadonlyArray<Rule>,
  bill: Bill,
  shares: ReadonlyArray<number>,
): Verdict {
  const broken = rules.find((rule) => !rule.holds(bill, shares))
  return broken ? violation('shares', `「${broken.name}」が破れた`, broken.name) : pass
}

export function lawOf(rules: ReadonlyArray<Rule>): OracleLaw {
  return {
    statement: rules.map((rule) => rule.name).join('、'),
    authority: 'src/vericoding/split_bill/properties.py',
    limits: 'この組の入力でだけ調べる。',
  }
}
