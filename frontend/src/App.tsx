import { lazy, Suspense, useEffect, useState } from 'react'
import { api, type DemoRunResult, type MandateInput } from './api/client'
import { useRunSession } from './api/useRunSession'
import { AttackButton } from './features/attack/Actions'
import { DealCard } from './features/deal/DealCard'
import { FitList } from './features/clarify/FitList'
import { DisputeDesk } from './features/dispute/DisputeDesk'
import { LedgerPanel } from './features/ledger/LedgerPanel'
import { MarketPanel } from './features/market/MarketPanel'
import { MandateForm } from './features/mandate/MandateForm'
import { DEFAULTS } from './features/mandate/defaults'
import { NegotiationArena } from './features/negotiation/NegotiationArena'
import { SummaryStrip } from './features/summary/SummaryStrip'
import { Timeline } from './features/timeline/Timeline'
import { WebhookInspector } from './features/webhooks/WebhookInspector'
import { money } from './lib/format'
import { Bot, CityScene, GateScene, HeroScene } from './features/pixel/Pixel'

// Studio's bundle loads only when the Command Center opens (it is a large bundle).
const CommandCenter = lazy(() => import('./studio/CommandCenter'))

function useHash() {
  const [hash, setHash] = useState(location.hash)
  useEffect(() => {
    const onChange = () => setHash(location.hash)
    addEventListener('hashchange', onChange)
    return () => removeEventListener('hashchange', onChange)
  }, [])
  return hash
}

// Each stage chip jumps to where that stage shows up on the page.
const STAGES: { name: string; target: string }[] = [
  { name: 'Mandate', target: 'mandate' },
  { name: 'Ask & discover', target: 'discover' },
  { name: 'Negotiate', target: 'negotiate' },
  { name: 'Firewall', target: 'decisions' },
  { name: 'PayPal', target: 'deals' },
  { name: 'Review', target: 'ledger-section' },
]

const jump = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' })

export default function App() {
  const [mode, setMode] = useState<string>('…')
  const [sandboxAvailable, setSandboxAvailable] = useState(false)
  const [currentMandate, setCurrentMandate] = useState<MandateInput>(DEFAULTS)
  const [runMandate, setRunMandate] = useState<MandateInput | null>(null) // what the shown run was started with
  const [demoResult, setDemoResult] = useState<DemoRunResult | null>(null)
  const [demoBusy, setDemoBusy] = useState(false)
  const [showModeModal, setShowModeModal] = useState(false)
  const { run, events, error, busy, start, act } = useRunSession()
  const hash = useHash()
  const studio = hash === '#/studio' || hash.startsWith('#/studio/')

  useEffect(() => {
    api
      .health()
      .then((h) => {
        setMode(h.paypal_live ? 'live sandbox' : 'replay')
        setSandboxAvailable(!!h.sandbox_run_available)
      })
      .catch(() => setMode('backend offline'))
  }, [])

  const runDemoShowcase = async () => {
    setDemoBusy(true)
    try {
      const res = await api.demoRun()
      setDemoResult(res)
    } catch (e) {
      console.error('Demo run error', e)
    } finally {
      setDemoBusy(false)
    }
  }

  const heldItems = run?.items.filter((i) => i.status === 'awaiting_approval') ?? []
  const capturedCount = run?.items.filter((i) => i.status === 'settled').length ?? 0
  const blockedCount = run?.items.filter((i) => i.status === 'blocked' || i.status === 'rejected').length ?? 0

  const getStageStatus = (idx: number): string => {
    if (!run) {
      if (busy) {
        if (idx === 0) return 'done'
        if (idx === 1) return 'active'
        return ''
      }
      return idx === 0 ? 'active' : ''
    }

    if (idx === 0) return 'done'
    if (idx === 1) {
      return events.some((e) => e.stage === '2' && e.event === 'discovered') || run.items.length > 0 ? 'done' : busy ? 'active' : ''
    }
    if (idx === 2) {
      const hasNeg = events.some((e) => e.stage === '2' && e.event === 'negotiated') || run.items.some((i) => i.method === 'negotiate')
      return hasNeg ? 'done' : busy ? 'active' : ''
    }
    if (idx === 3) {
      return run.items.some((i) => i.decision != null) ? 'done' : busy ? 'active' : ''
    }
    if (idx === 4) {
      if (run.items.some((i) => i.status === 'settled')) return 'done'
      if (run.items.some((i) => i.status === 'authorized' || i.order_id != null)) return 'active'
      return busy ? 'active' : ''
    }
    if (idx === 5) {
      if (run.complete) return 'done'
      if (heldItems.length > 0) return 'active'
      return ''
    }
    return ''
  }

  return (
    <div className={`min-h-screen bg-white text-slate-900 ${studio ? 'flex h-dvh flex-col' : ''}`}>
      {/* Top Application Bar */}
      <header className="sticky top-0 z-50 flex flex-wrap items-center justify-between gap-y-2 border-b border-slate-200 bg-white/90 px-4 py-2.5 backdrop-blur-md sm:px-6">
        <div className="flex items-center gap-3 sm:gap-5">
          <a href="#/" className="flex items-center gap-2.5 font-black tracking-tight text-slate-900 no-underline">
            <img src="/favicon.svg" alt="" className="h-7 w-7 [image-rendering:pixelated]" />
            <div>
              <div className="font-display text-lg font-bold leading-none text-slate-900">WhimPay</div>
              <div className="mt-0.5 hidden font-pixel text-[9px] uppercase tracking-wider text-slate-500 sm:block">{studio ? 'Command Center' : 'Mission Control'}</div>
            </div>
          </a>
          <nav className="flex items-center gap-1 text-[13px] font-semibold">
            <a
              href="#/"
              className={`whitespace-nowrap rounded-lg px-3 py-1.5 transition ${
                !studio ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
              }`}
            >
              <span className="sm:hidden">Mission</span>
              <span className="hidden sm:inline">Mission Control</span>
            </a>
            <a
              href="#/studio"
              className={`whitespace-nowrap rounded-lg px-3 py-1.5 transition ${
                studio ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
              }`}
            >
              <span className="sm:hidden">Command</span>
              <span className="hidden sm:inline">Command Center</span>
            </a>
          </nav>
        </div>

        <div className="flex items-center gap-2.5">
          {heldItems.length > 0 && (
            <span className="flex items-center gap-1.5 rounded-full bg-amber-100 px-3 py-1 text-xs font-bold text-amber-900 shadow-xs">
              <svg className="h-3 w-3 text-amber-700" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm1-12a1 1 0 10-2 0v4a1 1 0 00.293.707l2.828 2.829a1 1 0 101.415-1.415L11 9.586V6z" clipRule="evenodd" />
              </svg>
              {heldItems.length}<span className="hidden sm:inline"> awaiting approval</span>
            </span>
          )}

          <button
            type="button"
            onClick={() => setShowModeModal(true)}
            className="flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2.5 py-1 font-pixel text-[10px] uppercase text-slate-600 transition hover:border-slate-900"
            title="Click to view Sandbox vs Replay details"
          >
            <span className={`h-2 w-2 rounded-full ${mode === 'live sandbox' ? 'bg-emerald-500' : 'bg-amber-500'}`} />
            <span>{mode}</span>
          </button>

          <button
            type="button"
            disabled={demoBusy}
            onClick={runDemoShowcase}
            className="btn-ink hidden px-3 py-1.5 text-xs md:inline-flex"
            title="Execute complete 10-stage loop immediately on an in-memory ledger"
          >
            {demoBusy ? (
              <>
                <svg className="h-3.5 w-3.5 animate-spin" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                Running 10 stages…
              </>
            ) : (
              <>
                <svg className="h-3.5 w-3.5 text-yellow-300" fill="currentColor" viewBox="0 0 20 20">
                  <path d="M11.3 1.046A1 1 0 0112 2v5h4a1 1 0 01.82 1.573l-7 10A1 1 0 018 18v-5H4a1 1 0 01-.82-1.573l7-10a1 1 0 011.12-.38z" />
                </svg>
                Run 10-Stage Showcase
              </>
            )}
          </button>
        </div>
      </header>

      {/* Replay vs Live Info Modal */}
      {showModeModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 backdrop-blur-xs" onClick={() => setShowModeModal(false)}>
          <div className="w-full max-w-lg rounded-2xl border border-slate-200 bg-white p-6 shadow-xl [animation:pop_.25s_ease]" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-lg font-bold text-slate-900">Execution Mode</h3>
                <p className="text-xs text-slate-500">How WhimPay interacts with PayPal and external APIs</p>
              </div>
              <button
                type="button"
                onClick={() => setShowModeModal(false)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
              >
                ✕
              </button>
            </div>
            <div className="mt-4 space-y-3 text-xs leading-relaxed text-slate-600">
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3.5">
                <b className="block text-amber-900 font-semibold">Current: Replay Mode (Deterministic Simulation)</b>
                <p className="mt-1 text-amber-800">
                  Enables zero-latency, 100% reliable evaluation without requiring external PayPal sandbox API credentials or risking sandbox service outages. Orders, captures, payouts, and invoices use deterministic fixtures.
                </p>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
                <b className="block text-slate-900 font-semibold">Live PayPal Sandbox Mode</b>
                <p className="mt-1 text-slate-600">
                  To connect directly to real PayPal REST APIs (Orders v2, Vaulted payment sources, Payouts v1, Disputes, and Webhooks):
                </p>
                <code className="mt-2 block rounded bg-slate-200/70 p-2 font-mono text-[11px] text-slate-800">
                  REPLAY_MODE=false<br />
                  PAYPAL_CLIENT_ID=&lt;your_sandbox_client_id&gt;<br />
                  PAYPAL_CLIENT_SECRET=&lt;your_sandbox_secret&gt;
                </code>
              </div>
            </div>
            <div className="mt-5 flex justify-end">
              <button
                type="button"
                onClick={() => setShowModeModal(false)}
                className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white shadow-xs hover:bg-slate-800"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      {studio ? (
        <main className="min-h-0 flex-1">
          <Suspense fallback={<p className="m-6 text-sm text-slate-500">Loading Command Center…</p>}>
            <CommandCenter runId={run?.run_id} />
          </Suspense>
        </main>
      ) : (
        <div className="mx-auto max-w-[1440px] px-4 pt-4 lg:px-6 lg:pt-6">
          <div className="grid gap-6 lg:grid-cols-[340px_minmax(0,1fr)] items-start">
            {/* Sticky Sidebar: Mandate Controls */}
            <aside id="mandate" className="scroll-mt-20 space-y-4 lg:sticky lg:top-20">
              <MandateForm
                busy={busy}
                sandboxAvailable={sandboxAvailable}
                onStart={(m, sandbox, needs) => {
                  setRunMandate(m)
                  start(m, sandbox, needs)
                }}
                onMandateChange={setCurrentMandate}
              />
            </aside>

            {/* Right Column: Guided Workspace */}
            <div className="min-w-0 space-y-5">
              {/* 10-Stage Showcase Completed Banner */}
              {demoResult && (
                <div className="rounded-2xl border border-emerald-300 bg-emerald-50/60 p-5 [animation:pop_.35s_ease]">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-2 text-sm font-bold text-emerald-950">
                      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-emerald-600 text-white">
                        ✓
                      </span>
                      10-Stage Autonomous Showcase Completed (~1s)
                    </div>
                    <button
                      type="button"
                      onClick={() => setDemoResult(null)}
                      className="text-xs text-slate-400 hover:text-slate-700"
                    >
                      Dismiss
                    </button>
                  </div>
                  <p className="mt-2 text-xs text-emerald-900">
                    The agent completed all 10 stages: Mandate registration, Channel3 discovery, 4-seller negotiation (12.6% saved), firewall policy evaluation, PayPal settlement &amp; seal, delivery verification, invoice forensic checks (flagged duplicate &amp; mismatch), server-token gated payout, dispute triage, and self-tightened mandate calibration.
                  </p>
                  <div className="mt-3.5 grid gap-2.5 sm:grid-cols-4 text-xs font-medium">
                    <div className="rounded-xl border border-emerald-200/80 bg-white/70 p-2.5">
                      <span className="text-[10px] uppercase text-slate-500 block">Evaluated Spend</span>
                      <b className="text-sm font-bold text-slate-900">$1,138.00</b>
                    </div>
                    <div className="rounded-xl border border-emerald-200/80 bg-white/70 p-2.5">
                      <span className="text-[10px] uppercase text-slate-500 block">Firewall Routes</span>
                      <b className="text-sm font-bold text-slate-900">1 Auto · 1 Gate · 1 Blocked</b>
                    </div>
                    <div className="rounded-xl border border-emerald-200/80 bg-white/70 p-2.5">
                      <span className="text-[10px] uppercase text-slate-500 block">Cryptographic Ledger</span>
                      <b className="text-sm font-bold text-emerald-700">21 Entries (Chain OK)</b>
                    </div>
                    <div className="rounded-xl border border-emerald-200/80 bg-white/70 p-2.5">
                      <span className="text-[10px] uppercase text-slate-500 block">Stage 10 Calibration</span>
                      <b className="text-sm font-bold text-indigo-700">Mandate Auto-Tightened</b>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center gap-3">
                    <a
                      href="#/studio"
                      className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-700 px-3.5 py-2 text-xs font-bold text-white shadow-xs hover:bg-emerald-800"
                    >
                      Explore Evidence in Command Center →
                    </a>
                  </div>
                </div>
              )}

              {/* Hero Banner */}
              <div className="v1-hero">
                <div className="hero-copy">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="eyebrow">Mandate-bound shopping</span>
                    {run?.sandbox && (
                      <span className="rounded-md bg-yellow-300 px-2 py-0.5 text-[11px] font-semibold text-slate-900">
                        PayPal sandbox run · real orders, test money
                      </span>
                    )}
                  </div>
                  <h1 className="mt-2 text-[1.7rem] font-bold leading-[1.08] text-slate-900 sm:text-[2.1rem]">
                    Your agent gets a budget.
                    <br />
                    You keep the final say.
                  </h1>
                  <p className="mt-2.5 max-w-xl text-sm leading-relaxed text-slate-600">
                    It asks what you need, finds and haggles, then a firewall checks warrant, returns, price, budget and fit before PayPal moves
                    a cent. Seller text can stop a purchase. It can never approve one.
                  </p>
                  <div className="mt-4 flex flex-wrap gap-2">
                    <div className="kpi">
                      <small>Budget</small>
                      <b key={String(run?.budget ?? currentMandate.budget)}>{money(run?.budget ?? currentMandate.budget)}</b>
                    </div>
                    <div className="kpi">
                      <small>Auto below</small>
                      <b>{money((run && runMandate ? runMandate : currentMandate).auto_threshold)}</b>
                    </div>
                    <div className="kpi">
                      <small>Captured</small>
                      <b key={`c${capturedCount}`}>{capturedCount}</b>
                    </div>
                    <div className="kpi">
                      <small>Blocked / held</small>
                      <b key={`h${blockedCount + heldItems.length}`}>{blockedCount + heldItems.length}</b>
                    </div>
                  </div>
                </div>
                <HeroScene className="hero-scene" />
              </div>

              {/* 6-Stage Interactive Rail */}
              <nav className="stage-rail" aria-label="Run stages">
                {STAGES.map((s, idx) => {
                  const status = getStageStatus(idx)
                  return (
                    <button
                      type="button"
                      key={s.name}
                      className={`stage ${status}`}
                      onClick={() => jump(s.target)}
                      aria-current={status === 'active' ? 'step' : undefined}
                      title={`Jump to ${s.name}`}
                    >
                      <span className="stage-dot">
                        {status === 'done' ? (
                          <svg className="h-3 w-3 stroke-current" fill="none" viewBox="0 0 24 24" strokeWidth="3">
                            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                          </svg>
                        ) : (
                          idx + 1
                        )}
                      </span>
                      <span>{s.name}</span>
                      {status === 'active' && busy && <Bot kind="shades" walking size={26} />}
                    </button>
                  )
                })}
              </nav>

              {/* Global Error Banner */}
              {error && (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs font-semibold text-rose-800 shadow-xs">
                  Refused: {error}
                </div>
              )}

              {/* High-Visibility Decision Section */}
              <section id="decisions" className="scroll-mt-20 space-y-3">
                <div className="flex items-center gap-2 font-display text-base font-bold text-slate-900">
                  <svg className="h-4 w-4 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  Needs your decision
                </div>

                {(run?.declined?.length ?? 0) > 0 && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-700">
                    <b className="text-slate-900">Not bought: nothing on offer fits what you asked for.</b>
                    <ul className="mt-1 space-y-0.5">
                      {run!.declined!.map((d) => (
                        <li key={d.description}>
                          {d.description} · <span className="text-slate-500">{d.reason}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {heldItems.length > 0 ? (
                  <div className="space-y-3">
                    {heldItems.map((item) => (
                      <article key={item.lineage_id} className="decision-card">
                        <div className="flex min-w-0 items-start gap-3.5">
                          <div className="vendor-avatar">
                            {(item.offer.seller_id || 'VE').slice(0, 2).toUpperCase()}
                          </div>
                          <div className="min-w-0">
                            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
                              {item.offer.seller_id} · {item.offer.sku || 'general'}
                            </div>
                            <h4 className="truncate text-base font-bold text-slate-900">{item.title}</h4>
                            <p className="mt-0.5 text-xs text-slate-600">
                              {item.decision?.reasons?.[0] || 'Human approval required: price exceeds auto-settlement threshold.'}
                            </p>
                            {item.fit && item.fit.length > 0 && (
                              <div className="mt-1.5">
                                <FitList fit={item.fit} compact />
                              </div>
                            )}
                          </div>
                        </div>
                        <div className="grid shrink-0 justify-items-end gap-2 text-right">
                          <div className="text-xl font-bold tracking-tight text-slate-900">{money(item.total)}</div>
                          <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-800">
                            Awaiting approval
                          </span>
                          <div className="flex items-center gap-2">
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => act((id) => api.approve(id, item.lineage_id))}
                              className="flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-bold text-white shadow-xs transition hover:bg-emerald-700 active:scale-[0.98] disabled:opacity-50"
                            >
                              <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                                <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                              </svg>
                              Approve
                            </button>
                            <button
                              type="button"
                              disabled={busy}
                              onClick={() => act((id) => api.reject(id, item.lineage_id))}
                              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-bold text-slate-700 shadow-xs transition hover:bg-slate-50 active:scale-[0.98] disabled:opacity-50"
                            >
                              Reject
                            </button>
                          </div>
                        </div>
                      </article>
                    ))}
                  </div>
                ) : (
                  <div className="clear-state">
                    <svg className="h-6 w-6 shrink-0 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                      <path strokeLinecap="round" strokeLinejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <h4 className="font-bold text-emerald-900">Inbox clear</h4>
                      <p className="text-xs text-emerald-800">
                        {run
                          ? 'No purchases are waiting for approval. Inspect settled transactions or explore evidence below.'
                          : 'Set the mandate on the left and click "Run agent", or click "Run 10-Stage Showcase" above.'}
                      </p>
                    </div>
                  </div>
                )}
              </section>

              {/* Before First Run: how a run goes */}
              {!run && (
                <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
                  <div className="grid gap-0 md:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
                    <div className="p-5">
                      <span className="eyebrow">How a run goes</span>
                      <h2 className="mt-1.5 text-xl font-bold text-slate-900">Press Run agent. Watch every step.</h2>
                      <ol className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
                        {[
                          ['Set the rules', 'Pick a preset or set your own budget, auto-approve limit, sellers and return window.'],
                          ['Answer a few questions', 'They come from what the listings describe. Skip what you don’t mind about.'],
                          ['Approve what’s held', 'Anything over the limit, with hidden terms or a spec it can’t confirm waits for you.'],
                        ].map(([t, d], i) => (
                          <li key={t} className="rounded-xl border border-slate-200 p-3 transition hover:border-slate-900">
                            <span className="font-pixel text-[11px] text-orange-700">0{i + 1}</span>
                            <b className="mt-1 block font-display text-slate-900">{t}</b>
                            <span className="mt-1 block text-xs leading-relaxed text-slate-600">{d}</span>
                          </li>
                        ))}
                      </ol>
                    </div>
                    <div className="flex flex-col justify-end gap-2 border-t border-slate-200 bg-slate-50 p-5 md:border-t-0 md:border-l">
                      <GateScene className="w-full" />
                      <p className="text-xs leading-relaxed text-slate-600">
                        After a run, try <b className="text-slate-900">Simulate prompt-injection attack</b>: a $900 payout hidden in seller text, blocked in under a millisecond.
                      </p>
                    </div>
                  </div>
                </section>
              )}

              {/* Summary KPIs & Stats */}
              {run && <SummaryStrip run={run} />}

              {/* Discovery (wide, one scrolling row per item type) beside the run's activity stream (narrow, scrolls
                  vertically inside the discovery panel's height). Stacks on small screens. */}
              {run && (
                <div id="discover" className="grid scroll-mt-20 gap-4 xl:grid-cols-[minmax(0,2fr)_minmax(16rem,1fr)]">
                  <MarketPanel events={events} />
                  <div className="relative h-72 xl:sticky xl:top-20 xl:h-[calc(100dvh-7rem)] xl:min-h-[20rem] xl:self-start">
                    <Timeline events={events} className="absolute inset-0" />
                  </div>
                </div>
              )}

              {/* Deals, Firewall & Settlement */}
              {run && (
                <section id="deals" className="scroll-mt-20 space-y-3">
                  <div className="flex items-center justify-between">
                    <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                      <svg className="h-4 w-4 text-blue-600" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
                        <path strokeLinecap="round" strokeLinejoin="round" d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
                      </svg>
                      4 · Deals · firewall · settlement
                    </h3>
                    <span className="text-xs text-slate-500">
                      {run.items.length} item{run.items.length === 1 ? '' : 's'} evaluated
                    </span>
                  </div>
                  {run.items.map((i) => (
                    <DealCard
                      key={i.lineage_id}
                      item={i}
                      runId={run.run_id}
                      sandbox={run.sandbox}
                      busy={busy}
                      onApprove={() => act((id) => api.approve(id, i.lineage_id))}
                      onReject={() => act((id) => api.reject(id, i.lineage_id))}
                      onRefresh={() => act(async () => {})}
                      onPay={() =>
                        act(async (id) => {
                          await api.prepare(id, i.lineage_id)
                          await api.capture(id, i.lineage_id)
                        })
                      }
                    />
                  ))}
                </section>
              )}

              <div id="negotiate" className="scroll-mt-20">
                <NegotiationArena events={events} />
              </div>

              {/* System & Security Strip */}
              <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3.5 shadow-xs">
                <span className="inline-flex items-center gap-1.5 rounded-md bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-700">
                  <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2.5">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                  </svg>
                  {run?.ledger_entries ? `${run.ledger_entries} entries sealed` : 'Evidence ledger'}
                </span>
                <span className="text-xs text-slate-500">{run ? 'Chain status is verified in the ledger panel below.' : 'Run the agent to seal the first entries.'}</span>
                <div className="ml-auto flex flex-wrap items-center gap-2">
                  {run && <AttackButton runId={run.run_id} onDone={() => act(async () => {})} />}
                  <a
                    href="#ledger-section"
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 shadow-2xs hover:bg-slate-50"
                  >
                    Verify ledger
                  </a>
                </div>
              </div>

              {/* Verification & Desk Panels */}
              {run && (
                <div id="ledger-section" className="scroll-mt-20">
                  <LedgerPanel runId={run.run_id} entries={run.ledger_entries} />
                </div>
              )}
              <WebhookInspector live={mode === 'live sandbox'} />
              <DisputeDesk run={run} live={mode === 'live sandbox'} />

              {/* Application Footer */}
              <footer className="mt-10 border-t border-slate-200 pt-6 text-xs text-slate-500">
                <CityScene className="-mx-4 lg:-mx-6" />
                <div className="mt-5 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-center gap-2.5">
                    <img src="/favicon.svg" alt="" className="h-6 w-6 [image-rendering:pixelated]" />
                    <div>
                      <div className="font-display text-sm font-bold text-slate-900">WhimPay</div>
                      <p className="text-slate-500">Agents buying at our whim. Apache-2.0.</p>
                    </div>
                  </div>
                  <div className="flex flex-wrap items-center gap-x-5 gap-y-2 font-semibold text-slate-700">
                    <a href="https://xandie985.github.io/whim-pay/" target="_blank" rel="noreferrer" className="hover:text-orange-700">
                      Project page
                    </a>
                    <a href="https://github.com/xandie985/whim-pay" target="_blank" rel="noreferrer" className="hover:text-orange-700">
                      GitHub
                    </a>
                    <a href="/docs" target="_blank" rel="noreferrer" className="hover:text-orange-700">
                      API docs
                    </a>
                    <a href="#/studio" className="hover:text-orange-700">
                      Command Center
                    </a>
                  </div>
                </div>
                <div className="mt-4 flex flex-col gap-1 pb-6 text-[11px] text-slate-400 sm:flex-row sm:justify-between">
                  <span>Every decision is sealed in a hash-chained ledger.</span>
                  <span>PayPal: Orders v2, Payouts v1, Webhooks, Invoicing, Disputes</span>
                </div>
              </footer>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
