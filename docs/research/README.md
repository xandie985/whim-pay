# WhimPay research

Working notes on agentic commerce: what the industry is doing, what the literature says, and what that means for
WhimPay. We use this folder to study, plan experiments, and keep track of results.

Started 2026-11-23 from Linas Beliūnas's weekly fintech newsletter of 2026-11-22. The two stories we followed were
Visa's 22-agent benchmark and the agent-liability fight. We followed the links from there.

## Files

| File | What's in it |
|---|---|
| [00-newsletter-digest-2026-11-22.md](00-newsletter-digest-2026-11-22.md) | The newsletter's agentic-commerce stories, each with what it claims, what we could check, and why it matters to us |
| [01-visa-agentic-commerce-benchmark.md](01-visa-agentic-commerce-benchmark.md) | Visa's benchmark in depth: method, failure taxonomy, consistency numbers, the TV example, roadmap |
| [02-liability-disputes-evidence.md](02-liability-disputes-evidence.md) | Who pays when an agent buys the wrong thing: ChatGPT Wallet, Amex, Wells Fargo, JPMorgan, CSA and Lowenstein analyses, Reg E/Z |
| [03-protocols-and-players.md](03-protocols-and-players.md) | AP2, Visa Intelligent Commerce / TAP, Mastercard Agent Pay, Poppy (Meta + Sierra), Claude Commerce Agents, Klarna, PayPal |
| [04-literature-review.md](04-literature-review.md) | Academic work grouped by theme: elicitation, benchmarks, delegation/authorization, negotiation, injection, economics |
| [05-whimpay-gap-analysis.md](05-whimpay-gap-analysis.md) | How WhimPay's loop compares with the findings: what we already cover, and the gaps, with code references |
| [06-experiment-backlog.md](06-experiment-backlog.md) | Experiments we can run, each with a hypothesis, method, metric and the files it touches |
| [07-digest-bytebytego-mpp-2026-09-28.md](07-digest-bytebytego-mpp-2026-09-28.md) | Machine Payments Protocol: 402 challenge/credential/receipt, delegated keys, sessions, the "stranger customer" problem, checked against the IETF draft |
| [08-digest-linas-2026-09-06.md](08-digest-linas-2026-09-06.md) | PayPal–Stripe deal collapse, Grok Bot on Stripe Link (scoped single-use credentials), Claude Commerce Agents details |
| [09-industry-challenges.md](09-industry-challenges.md) | **Living catalog** of industry-wide challenges (C1–C13), where WhimPay stands on each, and signals to watch |
| [sources.md](sources.md) | Every source with a reliability tag |

## Conventions

- **Reliability tags** on every claim that came from outside:
  `[P]` primary source (company page, terms, filing, spec) ·
  `[A]` academic (peer-reviewed or preprint, verified to exist in OpenAlex or arXiv) ·
  `[S]` secondary press ·
  `[N]` newsletter/opinion (Linas's analysis, blogs).
  Numbers tagged `[S]` or `[N]` should be checked against the primary source before we quote them externally.
- **Dates are absolute.** Many sources here are less than a month old, so the field moves fast. Re-check status
  claims (e.g. "in development", "live in X markets") before relying on them.
- **Separate what we know from what we infer.** Our own interpretations go under *Implication for WhimPay* or
  *Our read*. They are kept apart from summaries of the sources.
- **Experiments**: when one runs, add a dated `## Result` section to its entry in `06-experiment-backlog.md` and
  link the eval output (e.g. `backend/eval/RESULTS.md`).

## The research thesis

Visa's benchmark turns the whole field's problem into numbers. **Most agent purchasing failures are failures of
fitness, not of permission.** In 23.1% of runs the agent bought something that didn't meet the shopper's needs,
and every one of those purchases would pass a spend cap, an allowlist and a biometric approval. WhimPay's firewall
is strong on permission: warrant, reversibility, price, budget. It has no notion of whether the item actually
satisfies the principal's requirements, and the ledger doesn't record which requirements the agent established
before buying.

Networks, issuers and lawyers are all converging on the record that's missing: an integrity-protected log of what
was asked, what was established, and what was approved. We already have a tamper-evident ledger and a dispute
desk, so we are well placed to supply that record. See [05](05-whimpay-gap-analysis.md) and
[06](06-experiment-backlog.md).

**Added 2026-12-04.** The Machine Payments Protocol designers make the same point about their own guardrail: a
capped signing key limits *how much* an agent spends, not *whether it buys the right thing*. Protocols are
standardising identity (Web Bot Auth), authority (mandates, delegated keys, scoped tokens) and settlement (MPP,
cards). None of them standardise fitness, evidence or recourse. That's where WhimPay can contribute. See
[09](09-industry-challenges.md).

## Adding a new source

1. Write a digest `NN-digest-<publisher>-<topic-or-date>.md`: each claim with a tag, what we checked, and *Our
   read*.
2. Add it to [sources.md](sources.md) and to the file table above.
3. Update [09-industry-challenges.md](09-industry-challenges.md): add to an existing challenge or open a new one.
4. If it exposes a gap or an experiment, add it to [05](05-whimpay-gap-analysis.md) or
   [06](06-experiment-backlog.md).

## Status

| Experiment | Status | Headline |
|---|---|---|
| E1 hidden-requirement harness | done 2026-11-23 | Current loop: 0/15 pass, 9 wrong buys, **0 blocked by the firewall** (3 auto-settled, 6 human-approved). Results in `backend/eval/RESULTS.md` |
| E2–E9 | proposed | See [06](06-experiment-backlog.md) |
| E10–E12 (scoped keys, MPP sessions, Web Bot Auth) | proposed 2026-12-04 | See [06](06-experiment-backlog.md) |
