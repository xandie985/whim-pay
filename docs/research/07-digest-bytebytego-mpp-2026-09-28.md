# Digest: ByteByteGo, "AI Agents Can Think. Now They Can Pay." (2026-09-28)

Source: ByteByteGo newsletter (Substack), based on an MPP event at Stripe HQ with speakers from Stripe and Tempo.
`[N]` Canonical post: <https://blog.bytebytego.com/p/ai-agents-can-think-now-they-can>.
The whole piece is about the **Machine Payments Protocol (MPP)**. Summarised in our own words. Sponsored sections
are left out.

Primary sources checked 2026-12-04: the IETF draft `draft-httpauth-payment-01` (Sept 2026) `[P]`, and Cloudflare's
MPP developer page `[P]`. See [sources.md](sources.md).

---

## 1. The problem MPP is aimed at

**Article's claim.** Online checkout assumes a human: someone reads the page, finds the price, types card details
and clicks buy. Automated clients now make a majority of HTTP requests (the article cites Cloudflare at ~57.5%
`[N]`, not checked). An agent can't reliably parse each site's own checkout. It needs the price, the payee and
the proof of payment in a fixed, machine-readable place.

## 2. What MPP is

**Article's claim.**
- Co-authored by Stripe and Tempo and launched 2026-03-18. The core is published as an HTTP authentication scheme
  called "Payment" and submitted to the IETF standards track. Free to implement.
- There are three protocol objects:
  - **Challenge**: the server's terms. ID, amount, currency, recipient, payment method, intent and expiry.
  - **Credential**: the client's proof of payment.
  - **Receipt**: the server's confirmation, returned with the resource.
- **Intents**: `charge`, `session` and `subscription`.
- The objects travel in **headers**: `WWW-Authenticate: Payment` (challenge), `Authorization: Payment`
  (credential), `Payment-Receipt` (receipt).
- **Rails are pluggable.** Each payment method (cards, stablecoins, processors) defines its own spec against
  the core.

**Checked** `[P]`. `draft-httpauth-payment-01` (Sept 2026) lists authors from Tempo Labs and Stripe, is
Standards Track, and is method-agnostic, with methods specified separately. The challenge goes in
`WWW-Authenticate` and the credential in `Authorization`. The draft also says servers should check ordinary
authentication first, so a 401 comes before any 402. Cloudflare's docs list Tempo stablecoins, Stripe cards and
wallets (via Shared Payment Tokens), and Lightning as methods. **Not confirmed:** whether an IETF working group
has adopted the draft. Earlier versions (`draft-ryan-httpauth-payment-01`, March, and `-00`, June) differ in
header naming. Re-check the datatracker before relying on any header detail.

## 3. How a paid request flows

**Article's claim.**
1. The agent requests a resource.
2. The server answers **402 Payment Required** with a challenge.
3. The agent checks amount, recipient, currency and expiry **from the signed payload**. There's no signup, form or
   API key.
4. The agent authorises against limits held in a **delegated signing key**, not in the model's reasoning. The key
   carries a spend cap per period, an expiry, a recipient allowlist and a scope. Typically there's one key per
   deployment, and each key can be revoked on its own.
5. The agent retries with a credential (a signed transaction, a paid invoice or a card token). Credentials are
   bearer instruments, so they **must never be logged or echoed in errors**.
6. The server verifies the credential with the rail, serves the resource and attaches a receipt.

**Rules that matter.**
- **No side effects before payment.** The unpaid request only records the challenge.
- **Single-use proofs.** A replayed credential is rejected.
- **Failures return another 402**, not a 401. It carries a fresh challenge and a structured problem type:
  `payment-insufficient`, `payment-expired`, `verification-failed` or `invalid-challenge`. The agent can read it
  and correct itself.
- On Stripe, a successful payment becomes a PaymentIntent in the merchant's normal balance. Tax, fraud,
  reporting and refunds work as usual, and **no customer record is created**.

## 4. Sessions: making sub-cent payments economic

**Article's claim.** Card and chain fees are flat per transaction, so below some amount it costs more to settle
than the payment is worth. That's why the web bundles access into subscriptions and credit packs. Agents buy in
bursts of thousands of tiny requests. In a **session**:
- the agent commits a deposit up front;
- it pays each request with a signed **IOU voucher**;
- the server checks only a signature per request, which takes milliseconds;
- it claims the total in **one** settlement at the end.

Unclaimed deposit returns automatically. The article's example is Drip: per-article reads paid from a Tempo
wallet, with the writer paid within milliseconds.

## 5. "When every customer is a stranger"

**Article's claim.** This is the most useful section for us.
- Removing signup also removes **who the buyer is**, their history, abuse controls (you can't ban an account),
  and the contact point for disputes and refunds. The seller sees only a **public key**.
- **Spend caps solve one problem only.** In the article's words, a capped key "doesn't stop an agent from spending
  correctly on the wrong things." The payment is valid, signed and final.
- Identity and disputes are being built as **separate layers**:
  - **Identity:** agents sign requests so a server can recognise an operator across a workflow. The article says
    these specs are backed by Visa and Cloudflare (see *Checked* below).
  - **Refunds:** MPP **defines no refund flow**. Session deposits return on their own. A one-off charge needs the
    seller to push funds back to the paying key, and whether that works depends on the rail.
- **Guardrails in the spec:**
  - per-deployment delegated keys, to stop a runaway agent;
  - **trust the signed payload over the description**, against sellers who quote one price in text and charge
    another;
  - **service directories are advisory**, not authoritative, on price and quality.
- **Adoption:** about 30,000 MPP transactions by August 2026 `[N]`. The article compares this to the App Store's
  first year: the volume is small, and the new kind of customer is what matters.

**Checked** `[P]`. The identity layer is **Web Bot Auth**. Agents sign requests with HTTP Message Signatures and
publish keys at `/.well-known/http-message-signatures-directory`. It's now an IETF working-group draft
(`draft-ietf-webbotauth-httpsig-protocol-01`, Oct 2026). Cloudflare says Visa's Trusted Agent Protocol and
Mastercard Agent Pay both use it as their agent-authentication layer, with a tag that marks a request as
*browsing* or *purchasing*.

---

## Our read: implications for WhimPay

1. **This validates our central thesis from a second direction.** Visa measured that wrong purchases pass every
   permission check ([01](01-visa-agentic-commerce-benchmark.md)). Here the MPP designers say the same about
   their own cryptographic guardrail: caps bound how much is spent, not whether the item is right. The fitness
   gap (G1) and the sealed requirements record (G2, E9) are the parts no protocol supplies.
2. **Two places to enforce a mandate.** MPP puts the limits in the *signing key* (cryptographic, cheap to verify,
   coarse: amount, period, payee, scope). WhimPay puts them in a *deterministic firewall* (richer: reversibility,
   price vs baseline, warrant, and later fitness). They fit together: **derive a scoped key from the mandate**, so
   that if the firewall is ever bypassed, the key's limits still hold. → E10.
3. **"Signed payload over description" is our warrant rule at the protocol level.** Seller text can already only
   escalate, never auto-settle. We should also flag any mismatch between the price in the text and the signed
   price. Treat it as a seller-trust signal (`s10_learn`) as well as an escalation.
4. **Recourse moves from the rail to the evidence.** Our dispute desk relies on PayPal's dispute process. On MPP
   rails there's no chargeback and no refund flow, so the only leverage is a producible record plus the seller's
   reputation. Our ledger matters more in this world, but `s08_defend` needs a path that doesn't assume a
   network dispute API. → G11.
5. **Sessions are a new spend pattern** our mandate doesn't model: thousands of tiny commitments under one
   deposit. Budget accounting, the ledger (one entry per voucher would bloat the hash chain; batch them per
   session), and the firewall's per-transaction cap all need a session-aware design. → G10, E11.
6. **Credential hygiene** is a cheap audit to do now. Check that no PayPal token, gate token or (later)
   credential is written to the ledger, logs or error bodies.
7. **"Out of scope (PayPal-centric)" no longer applies.** [03](03-protocols-and-players.md) set MPP aside because
   the hackathon build targeted PayPal. WhimPay is independent now, so a rail-agnostic settlement interface with
   PayPal and an MPP adapter is a sound architectural direction.
