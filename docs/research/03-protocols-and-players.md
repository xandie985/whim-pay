# Protocols and players (as of 2026-11-23, MPP / Web Bot Auth / Link rows added 2026-12-04)

Most of the status claims below come from secondary sources and dates vary between them. Check the primary repo or
newsroom before quoting.

## Payment and authorization protocols

| Protocol | Owner | Core mechanism | Status (reported) | Relevance to WhimPay |
|---|---|---|---|---|
| **AP2 (Agent Payments Protocol)** | Google; reportedly donated to the FIDO Alliance | **Signed mandates**: an *Intent Mandate* (what the user authorized) and a *Cart Mandate* (the exact cart approved), travelling with the transaction as verifiable credentials. Rail-agnostic (cards, bank, stablecoin) | v0.2 (reported 2026-04-28) `[S]`. Mastercard is a launch partner. Visa and Mastercard say it's compatible `[S]` | Our `Mandate` plays the Intent Mandate's role and the sealed terms play the Cart Mandate's. **An AP2-shaped export is a cheap interoperability win.** AP2 has been red-teamed for prompt injection (Debi & Zhu, arXiv 2601.22569 `[A]`) |
| **Visa Intelligent Commerce (VIC) + Trusted Agent Protocol (TAP)** | Visa | TAP layers agent legitimacy, user-agent binding and per-transaction auth on EMV 3-DS. Agentic tokens | Named in Visa's FY2026 10-K `[P]`. Developer pages say "in development" `[S]` | Visa's benchmark is likely to become VIC's rulebook `[N]`. Watch for a requirements-log rule |
| **Mastercard Agent Pay** | Mastercard | **Agentic Tokens**; "Verifiable Intent"; AP4M (agent-to-agent) in early access since 2026-10-20 | Live in Singapore and Malaysia; broadly available via certified processors in 2026 `[S]` | Same pattern: a token scoped to an agent and an intent |
| **ACP / OpenAI checkout + ChatGPT Wallet** | OpenAI (with Stripe for ACP) | Per-purchase approval with biometrics. Tokenized cards. Wallet goes around Stripe `[N]` | Wallet launched 2026-11-13 `[S]` | Shows the "approval as evidence" approach and its limits. See [02](02-liability-disputes-evidence.md) |
| **Poppy (Personal Agent Protocol)** | Sierra + Meta | Agents **identify themselves** to businesses. Customers grant **view**, **change**, or both. Users can set limits | 1.0 released (Nov 2026). OpenAI a design partner since 2026-10-09. Mercury, Synchrony, Turkish Airlines going live; Shopify reportedly live for all merchants `[P]/[S]` | Agent identity could feed our **warrant** factor. View/change scopes are a simpler delegation model than ours, and worth comparing |
| **MPP (Machine Payments Protocol)** | Stripe + Tempo | HTTP 402 with a "Payment" auth scheme: **Challenge** (`WWW-Authenticate: Payment`) → **Credential** (`Authorization: Payment`) → **Receipt**. Intents: charge, session, subscription. Rails plug in through per-method specs (Tempo stablecoins, Stripe cards/SPTs, Lightning). **Sessions** settle many signed IOU vouchers in one transaction. Limits live in a **delegated signing key** (cap per period, expiry, recipient allowlist, scope). **No refund flow** | Launched 2026-03-18. `draft-httpauth-payment-01` (Sept 2026, Standards Track; WG adoption unconfirmed) `[P]`. ~30k transactions by Aug 2026 `[N]` | **No longer out of scope**, since WhimPay is no longer PayPal-only. Delegated key = a cryptographic floor under our mandate (E10). Sessions are a spend pattern we don't model (G10, E11). No chargebacks (G11). See [07](07-digest-bytebytego-mpp-2026-09-28.md) |
| **x402** | Coinbase | HTTP-402 micro-payments for agents, stablecoin-first | Mentioned in comparisons `[S]` | Same 402 pattern as MPP. Compare when we build the MPP adapter |
| **Web Bot Auth** | IETF WG (Cloudflare, Google authors) | Agents sign HTTP requests (HTTP Message Signatures) and publish keys at `/.well-known/http-message-signatures-directory` | `draft-ietf-webbotauth-httpsig-protocol-01` (Oct 2026) `[P]`. Used as the auth layer by Visa TAP and Mastercard Agent Pay, with a browsing/purchasing tag `[P]` (Cloudflare) | The concrete way to close G6 (E12) |
| **Stripe Link agent wallet + Shared Payment Tokens** | Stripe | The customer approves each spend request. Link issues a **single-use virtual card** or an **SPT** scoped to merchant + amount. The agent authenticates with a per-customer OAuth token and never sees the card | Live. Grok Bot is a named user `[P]` | Mirrors our seal: a credential bound to one approved cart. Could mint from the seal |

## Agent products and platforms

| Player | What | Notes |
|---|---|---|
| **Klarna AI assistant** (2026-11-17) | Shopping, returns, bookings and admin in one chat. **Buys, and you pay only after it arrives** | Waitlist; small early-user group. Klarna is also in Adyen agentic checkout, where every purchase is confirmed `[S]`. Linas: "pay after it arrives" may be the strongest trust feature `[N]` |
| **Claude Commerce Agents** (2026-09-02) | Open Apache-2.0 blueprint: an **on-site shopping agent** plus a **merchant back-office agent** | Catalog-grounded prices and products. Merchant changes wait for human sign-off. **Checkout stays with the retailer**. Runs on the Messages API / Agent SDK / Managed Agents. Partners: Shopify, Visa, Mastercard, Accenture `[P]/[S]` |
| **Meta Muse** | Consumer agent; the main Poppy user | Amazon blocked Muse; Poppy addresses two of the risks behind that `[N]` |
| **xAI Grok Bot**, **Claude Duet** | Consumer agents that buy | Named in the newsletter as live deployments `[N]`. Grok Bot browses, builds the cart and **stops at checkout**. The human approves in Stripe Link, which mints a scoped single-use credential `[P]/[N]`. See [08](08-digest-linas-2026-09-06.md) |
| **Meta Project Hatch** | Consumer agent in testing: bookings, forms, purchases | ~$199.99/month floated `[N]` |
| **Starling "Talk to Transact"** | NL/voice-initiated bank transfers; final tap to authorise | End of 2026 `[N]` |
| **PayPal agent toolkit / "agent ready"** | Agent tools (orders, invoices, disputes: `list_disputes`, `accept_dispute_claim`, …). Buyer protection extended to agentic flows. Working with Google on AP2 | `[P]` developer docs. WhimPay deliberately calls PayPal REST directly because the toolkit has no spend cap, idempotency discipline or payout tool (see README) |

## The pattern across all of them

1. **Identity of the agent.** TAP, Agentic Tokens, Poppy and Amex registration all answer *which agent is this,
   and whose is it?*
2. **Scope of authority.** AP2 Intent Mandate, Poppy view/change and WhimPay's mandate all answer *what may it
   do?*
3. **Approval of the specific action.** AP2 Cart Mandate, ChatGPT Wallet biometrics and Adyen/Klarna confirmation
   all answer *did the human OK this cart?*
4. **Missing everywhere: what the agent established.** Nobody yet standardises a record of the requirements the
   agent uncovered and checked before building the cart. Visa's benchmark is the first public definition of it.

5. **Missing almost everywhere: recourse.** MPP defines no refund flow, and push rails have no chargeback.
   Card networks keep disputes, but their rules assume a human spender. See [09 › C5](09-industry-challenges.md).

WhimPay already has 2 and 3, sealed in a tamper-evident ledger. **Adding 4 could set WhimPay apart.** Getting 1
right (agent identity in the warrant factor) is table stakes for working with these networks.
