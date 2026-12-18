import { useState } from 'react'
import type { ClarifyResult, NeedInput, Question, RequirementT } from '../../api/client'

type Answers = Record<number, Record<string, string>> // need index -> attr -> chosen option ('' = don't mind)

const show = (v: boolean | number | string) => (v === true ? 'Yes' : v === false ? 'No' : String(v))

function toRequirement(q: Question, raw: string): RequirementT {
  const opt = q.options.find((o) => String(o) === raw)
  const value = typeof opt === 'boolean' ? opt : q.kind === 'number' ? Number(raw) : String(opt ?? raw)
  return { attr: q.attr, op: q.op, value, source: 'principal' }
}

/** Ask before buying: one question per attribute the listings describe. Every answer becomes a requirement the run
 * checks each pick against; "Don't mind" adds nothing. */
export function ClarifyPanel({
  result,
  needs,
  busy,
  onBuy,
  onBack,
}: {
  result: ClarifyResult
  needs: NeedInput[]
  busy: boolean
  onBuy: (needs: NeedInput[]) => void
  onBack: () => void
}) {
  const [answers, setAnswers] = useState<Answers>({})
  const set = (i: number, attr: string, v: string) => setAnswers((a) => ({ ...a, [i]: { ...a[i], [attr]: v } }))

  const answered = Object.values(answers).reduce((n, a) => n + Object.values(a).filter(Boolean).length, 0)

  const submit = () =>
    onBuy(
      needs.map((n, i) => {
        const qs = result.needs.find((r) => r.index === i)?.questions ?? []
        const reqs = qs.filter((q) => answers[i]?.[q.attr]).map((q) => toRequirement(q, answers[i][q.attr]))
        return { ...n, requirements: reqs }
      }),
    )

  const field = 'rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-800 focus:border-indigo-500 focus:outline-hidden'

  return (
    <div className="space-y-3 rounded-xl border border-indigo-200 bg-indigo-50/60 p-3">
      <div>
        <div className="text-sm font-bold text-slate-900">A few questions before I buy</div>
        <p className="text-xs text-slate-600">
          These come from what the listings describe. Answer what matters; leave the rest on "Don't mind". Anything a listing can't
          confirm goes to you for approval.
        </p>
      </div>
      {result.needs.map((n) => (
        <fieldset key={n.index} className="space-y-1.5">
          <legend className="text-xs font-bold text-slate-800">
            {n.description} <span className="font-normal text-slate-500">
              · {n.listings} listing{n.listings === 1 ? '' : 's'}
            </span>
          </legend>
          {n.questions.length === 0 ? (
            <p className="text-[11px] text-slate-500">The listings describe nothing to ask about. The run will flag what it can't confirm.</p>
          ) : (
            n.questions.map((q) => {
              const id = `q-${n.index}-${q.attr}`
              const v = answers[n.index]?.[q.attr] ?? ''
              return (
                <div key={q.attr} className="flex items-center justify-between gap-2">
                  <label htmlFor={id} className="text-xs text-slate-700">
                    {q.label}
                    {q.kind === 'number' ? (q.op === 'le' ? ', at most' : ', at least') : ''}
                    {q.described_by < q.listings && <span className="text-slate-400"> · {q.described_by} of {q.listings} listings say</span>}
                  </label>
                  <select id={id} value={v} onChange={(e) => set(n.index, q.attr, e.target.value)} className={field}>
                    <option value="">Don't mind</option>
                    {q.options.map((o) => (
                      <option key={String(o)} value={String(o)}>
                        {show(o)}
                      </option>
                    ))}
                  </select>
                </div>
              )
            })
          )}
        </fieldset>
      ))}
      <div className="grid grid-cols-[2fr_1fr] gap-2">
        <button
          type="button"
          disabled={busy}
          onClick={submit}
          className="rounded-lg bg-indigo-600 py-2 text-xs font-bold text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          {answered ? `Buy with ${answered} requirement${answered === 1 ? '' : 's'}` : 'Nothing more, buy'}
        </button>
        <button type="button" onClick={onBack} className="rounded-lg border border-slate-300 bg-white py-2 text-xs font-bold text-slate-700 hover:bg-slate-50">
          Back
        </button>
      </div>
    </div>
  )
}
