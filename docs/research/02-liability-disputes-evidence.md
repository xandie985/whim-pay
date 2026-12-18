# Liability, disputes and the evidence problem

*Who pays when an agent buys the wrong thing, and what record would settle it?* None of this is legal advice.
These are summaries of public analyses as of 2026-11-23.

## The core problem

Card dispute rules assume a person clicked "buy". In the agent case a person often **did** click, by approving a
cart the agent assembled. If the agent failed to uncover a requirement (Visa's TV case), the approval record shows
an authorized purchase, so the shopper's best route is a merchant return or a "not as described" claim. Neither is
a good fit when the item is exactly as described and just wrong for the shopper.

Fortune (Aug 2026) `[S]` notes that a disputed agent purchase involves **three separate records**: the retailer's,
the agent provider's and the payment service's. Settling the dispute means answering a question that spans all
three: did *this* agent, acting for *this* person, take *this* action within the limits of *this* task?

## Who has taken which position

| Actor | Position | Source |
|---|---|---|
| **OpenAI (ChatGPT Wallet, launched 2026-11-13)** | Every purchase gets an OpenAI approval screen and a biometric check (Face ID/Touch ID), and a network token so the agent never sees the PAN. The terms disclaim broad liability (purchases, fulfilment, disputes). Reported split: merchants handle returns and refunds, issuers handle declines and unrecognised charges, OpenAI handles Wallet faults and purchases that differ from what the user approved. No Wallet fee at launch | `[S]` multiple; CSA note `[P]` |
| **American Express** | April 2026 pledge to cover erroneous purchases by **agents registered with Amex**. A claim needs a **"purchase intent" document** showing the deviation from what was intended. Reportedly still in development with no launch date. One report says the terms bar agents from using cardmember logins | `[S]` |
| **Wells Fargo** | Reported Section 15: any instruction, action or transaction an AI agent initiates is **deemed authorized** by the customer, without further bank verification. Effective 2026-11-24. Revoking access means notifying the bank, not just disabling the app | `[S]` |
| **JPMorgan Chase** | Reported to be blocking outside agents from acting inside customer accounts, with some read-only open-banking access allowed | `[S]` |
| **Worldpay** (quoted) | "No liability shift exists yet." | `[S]` |
| **Regulators** | No CFPB guidance on AI agents as of early Nov 2026 `[S]`. UK HM Treasury consulted on modernising payment services (July–Oct 2026) `[P]` via CSA. US Sen. Warner's AI AGENT Act is mentioned `[S]` |

## CSA research note, "Agents at the Checkout" (2026-11-15) `[P]`

Cloud Security Alliance, AI Safety Initiative. These are CSA's own inferences.

- **Where the evidence sits.** The most useful evidence (the user's original instruction, the agent's reasoning,
  and the exact confirmation screen the user approved) is held by the **agent platform**, not the issuer or
  merchant. OpenAI's merchant docs relay network-level signals (IP prefix, locale, user agent via the `Forwarded`
  header) but describe **no mechanism to share the conversation or decision trace**.
- **Scenario allocation (CSA's view):**
  - Agent picks the wrong item and the user approves → treated as **authorized**. The remedies are merchant returns
    and "not as described" categories.
  - Prompt injection steers the agent and the user approves the manipulated cart → **unresolved**.
  - An unauthorized-use claim is hard to sustain when the record shows biometric approval of the exact cart.
  - Future *standing* delegation within preset limits → **unresolved**. The Reg E "furnished access device"
    exclusion may apply.
- **Record types named:** AP2 Intent Mandate and Cart Mandate (signed verifiable credentials), signed request
  headers, Web Bot Auth signatures, the `Forwarded` header, Payment Account Reference values, order-confirmation
  snapshots, the conversation record, and delegation scopes recorded at grant time.
- **Recommendations:**
  - The record should be producible on request, in a standard format, with integrity protection.
  - Confirmation screens should **compare the cart against the original instruction**.
  - **Spending caps should be enforced in code**, not left to SDK defaults.
  - Delegation scopes should be recorded at grant time.
  - Dispute evidence should be portable.
  - Injection-induced purchases need an explicit allocation.
  - Merchants need retention and production processes for agent-order evidence.
- **Regulation cited:** Reg E (12 CFR 1005.2, unauthorized EFT). Reg Z (12 CFR 1026.12, unauthorized use and the
  $50 cap; 1026.13, billing-error resolution; claims and defenses). Card-network dispute categories.

## Lowenstein Sandler, "Who Said 'Buy'? Agentic Payments and the Evidence Problem" (2026-10-13) `[P]`

A general-counsel checklist rather than a liability theory.

- Whether a purchase was authorized "may depend on the payment method, the authority delegated, and the facts."
  Reg E covers consumer EFTs; card-network rules and commercial agreements raise different questions.
- **Agent records:** intent mandates, cart mandates, delegated authority scopes, agent identity credentials,
  transaction artifacts, activity logs. What matters is whether they can be **authenticated, preserved, linked to
  a specific transaction, and produced**. The authors propose a "parallel evidentiary framework" covering both the
  transaction and the delegated authority.
- **Three cases to keep apart:** a *misbehaving legitimate* agent, a *compromised* agent, and an *impersonating*
  agent. Each may lead to a different outcome.
- **Recommendations:**
  - a fraud policy that separates verified agents from unverified automation;
  - approval thresholds and segregation of duties that account for a non-human initiator;
  - retention schedules and litigation holds for agent logs;
  - clear ownership of who can suspend a compromised agent's credentials, and how fast;
  - a review of cyber, crime and social-engineering insurance;
  - an open question on whether zero-knowledge proofs can substitute for records.

## Our synthesis

1. **Approval ≠ correct agent behaviour.** Every source agrees approval logs aren't enough. The missing record is
   *what the agent established before proposing the cart*.
2. **Two records are emerging as standard:** what was authorized (mandate/intent) and what was approved
   (cart/confirmation). A third, **what was established** (requirements with provenance), isn't standardised yet.
   That's the gap Visa's benchmark points to and the one Amex's "purchase intent" claim would need.
3. **Integrity and portability matter as much as content.** CSA calls for integrity-protected, producible,
   standard-format records. WhimPay's hash-chained ledger plus off-machine checkpoints already gives integrity; we
   don't yet export it in a portable format.
4. **The compromised vs misbehaving distinction maps onto our firewall.** Prompt injection (compromised) is a
   *warrant* failure. A wrong item (misbehaving legitimate) is a *fitness* failure, and we have no factor for it.

## Implications for WhimPay

- Add a **requirements record** to the ledger: each requirement, its provenance (stated / elicited / listing-field
  / assumed), and the listing evidence used to check it. Seal it *before* the decision.
- Make the evidence brief from the dispute desk (`s08_defend.py`) cite that record. It could double as an
  **Amex-style "purchase intent" export**.
- Shape the export like AP2 Intent and Cart mandates so it can be read alongside the network formats. See
  [03](03-protocols-and-players.md).
- Keep the CSA recommendation "caps enforced in code, not SDK defaults" as a design principle. It already
  describes our firewall, and it's why we don't use `@paypal/agent-toolkit` (see the README).
