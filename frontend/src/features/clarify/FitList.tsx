import type { FitCheckT, ReqValue } from '../../api/client'

const OP = { eq: 'is', ge: 'at least', le: 'at most', in: 'one of' } as Record<string, string>

const show = (v: unknown) => (v === true ? 'yes' : v === false ? 'no' : Array.isArray(v) ? v.join(', ') : String(v))

const mark = {
  met: { sym: '✓', cls: 'text-emerald-700', note: (l: unknown) => `listing says ${show(l)}` },
  unmet: { sym: '✗', cls: 'text-rose-700', note: (l: unknown) => `listing says ${show(l)}` },
  unknown: { sym: '?', cls: 'text-amber-700', note: () => "listing doesn't say" },
} as const

const label = (attr: string) => attr.replace(/_/g, ' ')

/** What the buyer asked for, checked against what the listing says. Shown wherever a purchase is reviewed, so an
 * approver sees fit, not just the cart. */
export function FitList({ fit, compact = false }: { fit?: FitCheckT[] | null; compact?: boolean }) {
  if (!fit) return null
  if (fit.length === 0) return <p className="text-xs text-slate-500">No requirements beyond the request.</p>
  return (
    <div className={compact ? '' : 'rounded-lg border border-slate-200 bg-white/70 p-2'}>
      {!compact && <div className="mb-1 text-[11px] font-bold uppercase tracking-wider text-slate-500">What you asked for</div>}
      <ul className="space-y-0.5 text-xs">
        {fit.map((f) => {
          const m = mark[f.status]
          return (
            <li key={f.attr}>
              <span className={`font-bold ${m.cls}`}>{m.sym}</span> {label(f.attr)} {OP[f.op] ?? f.op} <b>{show(f.value as ReqValue)}</b>{' '}
              <span className="text-slate-500">· {m.note(f.listed)}</span>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
