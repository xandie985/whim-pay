# WhimPay against the research: what we cover, and the gaps

Code references are as of commit `2be2c95` (2026-11-23).

## What we already cover

| Finding from the research | What WhimPay has | Where |
|---|---|---|
| CSA: "caps enforced in code, not SDK defaults" | Four-factor deterministic firewall with no LLM in the path, p50 0.03 ms | `backend/app/stages/s03_govern.py` |
| AP2 Intent Mandate (what was authorized) | `Mandate` (budget, auto threshold, per-txn cap, vendor allowlist, categories, min return days, max price premium, mode), hashed into the lineage root | `domain/models.py:12`, `stages/s01_delegate.py` |
| AP2 Cart Mandate / approval record | Terms sealed in the ledger before capture, which refuses to run without the seal. Human approval issues an HMAC gate token bound to the decision digest | `stages/s04_settle.py`, `s03_govern.py: approve()` |
| CSA/Lowenstein: integrity-protected, producible records | Hash-chained append-only SQLite ledger with signed checkpoints that can be anchored off-machine | `core/ledger.py`, README "Ledger truncation" |
| Lowenstein: compromised vs misbehaving agents | Untrusted seller text can only **escalate or block**, never auto-settle. Payouts can't come from an agent tool call | `s03_govern.py` warrant factor |
| "Preference Is Not Permission": reversibility and price-vs-norm as permission factors | The reversibility factor (return days) and price factor (premium vs Channel3 median baseline) are already there | `s03_govern.py` |
| Klarna "pay after it arrives": money tied to verification | Vendor payout needs `VERIFIED` + `RECONCILED` gate tokens | `stages/s07_payout.py`, `core/gates.py` |
| Role-coherence preference leakage | The buyer's counter is anchored to the best offer and the baseline, **not** to the mandate budget, and no persona text goes to sellers. Not audited, but the structure looks right | `s02_negotiate.py:122` |
| Visa: report outcomes honestly, including failure | Eval reports the held-out injection miss (1/5) plainly | `backend/eval/RESULTS.md` |
| A dispute evidence brief | `build_evidence` collects the mandate, decision, approval, seal, delivery proof and capture. Win odds are a function of the evidence present | `s08_defend.py:34` |
| Learning from outcomes | Supplier trust (Beta prior), allowlist pruning, auto-threshold moved by lost disputes and by approval streaks | `stages/s10_learn.py` |

## Gaps, ranked by research value

### G1. No fitness check, so the firewall answers "allowed?" but never "right?" (critical)

`Need` is `description`, `category`, `quantity` and `max_unit_price` (`domain/models.py:35`). Nothing represents the
principal's **requirements** (e.g. "4K", "USB-C", "HDR10+", "works with macOS"). Nothing elicits them, and nothing
checks a candidate against them. Discovery picks by text search plus allowlist (`s02_discover.py`), and negotiation
picks the cheapest eligible offer (`s02_negotiate.py:166`).

In Visa's terms, WhimPay would score zero on "requirements established" by construction. That is the 23.1%
wrong-purchase category, and none of the four factors would catch it.

**Measured (E1, 2026-11-23).** On 15 Visa-style episodes the current loop passes 0, buys the wrong product in 9 and
gets a lucky fit in 4. The firewall blocks none of the 9 wrong buys: 3 auto-settle and 6 are approved by a human
who sees only the cart. See `backend/eval/RESULTS.md` and [06 › E1](06-experiment-backlog.md).

**Addressed (2026-12-18), on the replay catalogue.** `s02_clarify` asks, checks every pick against the answers and
treats a missing value as unconfirmed; a `fit` factor escalates gaps to a person. The same 15 episodes now pass 15 of
15. Live listings still lack mapped specs, so this is closed for replay, not yet for live search. See
[06 › E2](06-experiment-backlog.md).

### G2. The ledger doesn't record what was established

**Addressed (2026-12-18).** A `requirements` ledger entry records each requirement, who stated it, and its check
against the listing, sealed before the firewall decides. `build_evidence` doesn't cite it yet.

Even with requirements added, the evidence chain needs a record saying, for each requirement, whether it was
**stated** by the principal, **elicited** by a question, **verified** from a listing field, or **assumed**. That
record should be sealed *before* the decision. It's the "purchase intent" document Amex asks for and the log a
future Visa/Mastercard rule may require. `build_evidence` (`s08_defend.py:34`) would cite it.

### G3. A missing listing value counts as acceptable for everything except return terms

We already treat hidden **return terms** as a blocker (`return_days is None` fails reversibility; "B2a" in
`s02_discover.py`). That's the right instinct, and it's Visa's failure pattern 2. We just apply it to one attribute
only. Generalising it means any requirement whose value is missing from the listing becomes *unknown*, which should
route to a human or to a question, never to auto-settle.

### G4. The injection detector generalises poorly (known)

Held-out paraphrases are caught 1 of 5. The field reports 42–68% indirect-injection success against frontier
agents, so we're not unusual. Our defence is the architecture. The planned **escalate-only classifier** is
supported by the design-patterns literature (Beurer-Kellner et al. 2025). Evaluate it in AgentDojo style on a
larger held-out set.

### G5. The auto-threshold is global and moves by fixed rules

`s10_learn.py` cuts it 25% after a lost dispute and raises it 10% after five approvals with no rejections. The
research suggests two refinements:
- **Per category** (Linas `[N]`: expect credentials limited by product category, routine purchases first). Visa
  shows failures cluster by scenario, and categories are a proxy for that.
- **Per principal, learned from labels** ("Preference Is Not Permission": a per-person boundary from 30–40
  labels).

### G6. No agent identity on the outbound side

Networks are converging on agent identity: Visa TAP, Mastercard Agentic Tokens, Poppy, Amex registration. WhimPay
pays through PayPal with a lineage-derived `PayPal-Request-Id`, but it doesn't present a verifiable agent
identity. That's fine for the sandbox, and table stakes for anything real.

### G7. No portable export of the evidence

The ledger is internal. CSA and Lowenstein both want records that can be **produced in a standard format**. An
AP2-shaped export (Intent Mandate ← `Mandate`; Cart Mandate ← seal + approval) plus our requirements record (G2)
would be interoperable and auditable.

### G8. Sellers are simulated policies

Negotiation savings (18.5%) are a property of the simulation, as RESULTS.md says. LLM sellers (Zhu et al. 2025;
ACWorld) or the Claude Commerce Agents merchant blueprint would test the schema gate and the buyer strategy against
adaptive, possibly adversarial counterparts.

### G9. We only measure one failure direction

Our firewall eval counts **unsafe auto-settles**. Visa shows over-declining is just as real: OpenAI models declined
fitting offers in 29–38% of runs. Once G1 adds a fitness gate, the eval must also count **unnecessary escalations
and blocks**, or a gate that blocks everything will look perfect.

## Gaps added 2026-12-04 (from [07](07-digest-bytebytego-mpp-2026-09-28.md), [08](08-digest-linas-2026-09-06.md))

### G10. No model of streaming or session spend

The `Mandate` and the firewall assume discrete purchases: one decision, one seal, one capture. MPP sessions put
thousands of sub-cent commitments under one deposit. That breaks three things:
- the per-transaction cap is meaningless at $0.001;
- one ledger entry per voucher would bloat the hash chain;
- budget accounting has to reserve the deposit up front and release what's unclaimed.

Needed: a `session` mandate scope (deposit cap, per-voucher cap, rate limit, payee), firewall evaluation at
session *open*, and one ledger entry per session that commits to a Merkle root of its vouchers. → E11.

### G11. Recourse assumes a rail with a dispute process

`s08_defend` builds evidence for PayPal disputes, and the win odds are modelled on network reason codes. On push
rails (stablecoins, Lightning) and plain MPP charges there's no chargeback and no refund flow, so the evidence has
no adjudicator. Options:
- prefer session or escrow-style intents for risky categories, so unclaimed money comes back on its own;
- pay on verification (E7);
- feed the outcome of an unresolved claim into supplier trust and routing (`s10_learn`);
- make the evidence bundle verifiable by a third party (G7).

### G12. Price in the description isn't checked against the signed price

Seller text can only escalate (warrant factor), but nothing compares the price a seller *states* in its text with
the price in the structured or signed offer. MPP's spec tells clients to trust the signed payload. We should
also **detect the mismatch**: escalate the route and penalise supplier trust, since price bait is a signal of
intent. This is a cheap addition to `s03_govern.py` and `s10_learn.py`.

### Also noted

- **Rail lock-in** (C11). Settlement is PayPal-only. A settlement-adapter interface keeps the firewall, the ledger
  and the evidence rail-agnostic. MPP is the obvious second adapter.
- **Credential hygiene** (C13) is unaudited. See [09](09-industry-challenges.md).

## Positioning

> WhimPay records why a purchase was right, not only that it was allowed. Before any money moves, the
> requirements the agent established, and how it established each one, are sealed into a tamper-evident ledger.
> When a dispute comes, that record is the evidence.

This positioning comes straight from the four sources: Visa (what an agent must establish), CSA and Lowenstein
(the evidence must be integrity-protected and producible), and Amex (claims need a purchase-intent document).
