# Industry-wide challenges for payment agents

A living catalog of the open problems that every agent-payments effort runs into, whoever builds it. For each one
we list what the industry is trying, where WhimPay stands, and the gap or experiment that addresses it. It pulls
together [00](00-newsletter-digest-2026-11-22.md)–[08](08-digest-linas-2026-09-06.md). Add new sources here as
they come in.

Last updated 2026-12-04. Status words: **covered** (we have it and it's measured or tested) · **partial** ·
**gap** · **out of scope** (for now, with a reason).

---

## Summary

| # | Challenge | WhimPay today | Next step |
|---|---|---|---|
| C1 | Wrong but authorized purchases (fitness) | **gap**, measured: 0/15 in E1 | G1 → E2, E3 |
| C2 | Evidence and liability allocation | **partial**: sealed ledger, no requirements record | G2, G7 → E9 |
| C3 | Agent identity (know your agent) | **gap** | G6 → E12 |
| C4 | Delegated authority and its enforcement point | **partial**: app-level mandate only | E10 |
| C5 | Recourse without accounts or chargebacks | **partial**: PayPal disputes only | G11 |
| C6 | Micropayment economics and streaming spend | **gap** | G10 → E11 |
| C7 | Adversarial content: injection, poisoned catalogs, price bait | **partial**: architecture holds, detector 1/5 held-out | G4 → E4 |
| C8 | Coverage vs structure (open web vs protocol gardens) | structured side, by choice | positioning |
| C9 | Discovery and counterparty trust | **partial**: Beta-prior supplier trust | E6 |
| C10 | Two failure directions: over-asking and over-declining | **partial**: harness measures it | G9, E3 |
| C11 | Platform concentration and rail lock-in | **gap**: PayPal-only | rail-agnostic settlement |
| C12 | Seller-side loss of funnel and identity | **out of scope**: we're buyer-side | note only |
| C13 | Credential hygiene (bearer secrets) | **unaudited** | quick audit |

---

## C1. Wrong but authorized purchases

**The problem.** The agent buys something every control approves but that doesn't meet the principal's needs.
Visa: 23.1% of runs bought a non-fitting product, and 54% of failed runs still ended in a purchase
([01](01-visa-agentic-commerce-benchmark.md)). The MPP designers concede the same about cryptographic caps: they
bound how much, not what ([07](07-digest-bytebytego-mpp-2026-09-28.md)).
**Industry.** Nobody standardises it. Visa's benchmark is the first public definition. Card networks may
respond by limiting agent credentials by category `[N]`.
**WhimPay.** E1 measured 0/15 passes, with 9 wrong buys and **0 blocked**. → G1, E2 (deterministic fitness
factor), E3 (elicitation).

## C2. Evidence and liability allocation

**The problem.** When an agent's purchase goes wrong, who pays? Approval screens record *that* a human tapped,
not whether the agent understood. Regulation E/Z and chargeback rules assume a human spender, and standing
approvals break that assumption ([02](02-liability-disputes-evidence.md), [08](08-digest-linas-2026-09-06.md)).
**Industry.**
- Lab wallets disclaim liability (ChatGPT Wallet).
- Amex covers errors by registered agents, with a purchase-intent document.
- Wells Fargo and JPMorgan push risk to the customer.
- SpaceXAI pledges to make users whole `[N]`.
- CSA and Lowenstein call for integrity-protected, producible records.

**WhimPay.** We have a hash-chained ledger, sealed terms and an evidence brief. Missing: the requirements record
and a portable export. → G2, G7, E9.

## C3. Agent identity: know your agent

**The problem.** Without accounts, the seller sees only a key or a token. It can't tell which operator, which
principal, or whether this is the same buyer under a new key ([07](07-digest-bytebytego-mpp-2026-09-28.md)).
**Industry.**
- **Web Bot Auth**, an IETF WG draft: HTTP Message Signatures with a published key directory. Visa TAP and
  Mastercard Agent Pay use it as their authentication layer, with a browsing/purchasing tag.
- Mastercard Agentic Tokens.
- Poppy agent self-identification.
- Amex agent registration.

**WhimPay.** We present no verifiable agent identity on outbound requests. → G6, E12.

## C4. Delegated authority and where it's enforced

**The problem.** The principal has to express what the agent may do, and that limit has to hold even if the
agent misbehaves.
**Industry.**
- AP2 Intent and Cart Mandates (signed credentials).
- MPP delegated keys: cap per period, expiry, recipient allowlist, scope, one key per deployment, each
  revocable.
- Stripe SPTs and single-use cards scoped to merchant + amount.
- Poppy view/change scopes.

**WhimPay.** A rich mandate enforced by a deterministic firewall, i.e. in application code. Nothing enforces it
*below* the app. Defence in depth means deriving a scoped key or credential from the mandate or the seal. → E10.

## C5. Recourse without accounts or chargebacks

**The problem.** MPP defines no refund flow. One-off payments on push rails (stablecoins, Lightning) are final, so
refunds depend on the seller's goodwill and the rail. Card rails keep chargebacks.
**Industry.** Session deposits return automatically when unclaimed. Otherwise this is unsolved.
**WhimPay.** `s08_defend` builds evidence for PayPal disputes. On rails with no dispute API, the evidence has
nobody to judge it. Options: escrow-like session deposits, **pay on verification** (E7), seller reputation that
affects future routing, and a portable evidence bundle a seller or arbitrator can verify. → G11.

## C6. Micropayment economics and streaming spend

**The problem.** Flat per-transaction fees make sub-cent payments uneconomic, but agents buy in bursts of
thousands of tiny requests.
**Industry.** MPP sessions: a deposit, signed IOU vouchers, one settlement at the end. x402 takes a similar
HTTP-402 approach.
**WhimPay.** The mandate models discrete purchases only. There's no session budget, no voucher accounting and no
way to batch vouchers in the ledger. → G10, E11.

## C7. Adversarial content

**The problem.** Untrusted sellers and listings try to steer the agent:
- prompt injection in listings and reviews;
- poisoned catalogs;
- a description that quotes one price while the signed payload charges another;
- agent-specific pricing.

The field reports 42–68% indirect-injection success against frontier agents
([04](04-literature-review.md)).
**Industry.** MPP: trust the signed payload, treat directories as advisory. AP2 has been red-teamed (Debi & Zhu).
**WhimPay.** Seller text can only escalate. The schema gate drops malformed offers. The regex detector catches
1/5 held-out paraphrases. → G4, E4. New: a **description/payload mismatch** check that escalates and lowers seller
trust (G12).

## C8. Coverage vs structure

**The problem.** Browser agents with scoped cards reach every merchant but inherit CAPTCHAs, logins, anti-bot
walls, merchant bugs and thin audit trails. Protocol gardens (UCP/AP2, ACP) are clean but cover only merchants
who opt in, and integration snags such as tax and inventory stall them ([08](08-digest-linas-2026-09-06.md)).
**WhimPay.** We sit on the structured side: Channel3 search and PayPal REST. That's the right side for evidence
quality. State it in the positioning, and track how many merchants are reachable.

## C9. Discovery and counterparty trust

**The problem.** Agents need directories of services and prices, and those directories can be gamed. Model
quality turns into economic advantage when agents trade with each other (Anthropic "Project Deal", `[N]`,
unverified).
**WhimPay.** Beta-prior supplier trust, allowlist pruning, and the Channel3 median as an advisory price baseline.
Sellers are simulated. → E6 (adaptive / LLM sellers).

## C10. Two failure directions

**The problem.** Asking too little causes wrong buys. Asking too much, or declining too readily, kills
usefulness. In Visa's runs some models declined fitting offers 29–38% of the time.
**WhimPay.** The E1 harness reports wrong-decline rate and questions per run (7.3 for the full ladder). → G9, E3
(question budget).

## C11. Platform concentration and rail lock-in

**The problem.** Whoever issues the agent's credential collects fees and data on every transaction. Stripe is
assembling routing, rails, wallets, billing and credentials. The labs' wallets route around processors. The
PayPal–Stripe deal shows how fast the platform map can change ([08](08-digest-linas-2026-09-06.md)).
**WhimPay.** Settlement is PayPal-only. → Define a settlement-adapter interface (PayPal today, MPP next) so the
firewall, the ledger and the evidence don't depend on the rail.

## C12. Seller-side loss of funnel and identity

**The problem.** Sellers lose signups, free-tier conversion signals, upsell pages, sales contacts and account-level
abuse control ([07](07-digest-bytebytego-mpp-2026-09-28.md)).
**WhimPay.** Out of scope: we're the buyer's agent. One future angle: a seller kit that accepts WhimPay's
evidence bundle and agent identity in place of an account.

## C13. Credential hygiene

**The problem.** Payment credentials are bearer instruments. MPP forbids logging them or echoing them in errors.
**WhimPay.** Not audited. Check `core/ledger.py`, the logs and the error handlers in `api.py` and
`integrations/paypal.py` for tokens, `PayPal-Request-Id` misuse and gate tokens in error bodies. Add a test that
greps ledger payloads for secret patterns.

---

## Signals to watch

- The first Visa or Mastercard **dispute rule for agent-error purchases**: does it require a log of
  requirements, or only proof of approval?
- **Standing approvals** going live in a consumer agent (e.g. Grok Bot accepting weekly allowances).
- **IETF status** of `draft-httpauth-payment` (WG adoption?) and `draft-ietf-webbotauth-httpsig-protocol`.
- **MPP volume** beyond the ~30k transactions reported for August 2026 `[N]`.
- Whether MPP or AP2 adds a **refund / dispute** extension.
- Claude Commerce Agents' **published methodology** for the 35% cart-size claim.
