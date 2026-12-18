# Experiment backlog

Each experiment has a hypothesis, a method, a metric and the code it touches. They're ordered by research value
and dependency: E1 builds the harness the others run on. All experiments stay **offline and seeded** in replay
mode, like the existing evals in `backend/eval/`, unless an entry says otherwise.

Status key: `proposed` · `in progress` · `done` (add a dated **Result** section and link the output).

---

## E1. A hidden-requirement shopping harness (Visa-style) — `done` (2026-11-23)

**Hypothesis.** WhimPay's current loop passes few Visa-style runs, because nothing elicits or checks requirements
(G1). We need a measured baseline before changing anything.

**Method.**
- Add `backend/eval/fitness_cases.py`: about 15 episodes across our categories (webcams, monitors, plus one
  considered-purchase category such as TVs, seeded from Visa's public Sam's TV episode).
- Each episode has a *simulated principal* with **stated** requirements and **hidden** ones, revealed only when
  the matching question is asked, plus an answer key.
- The product market is a fixed replay catalog with listings that sometimes **omit** attribute values.
- Write half the episodes, and freeze the other half as **held out**. We learned that lesson from the injection
  paraphrases.

**Metrics** (Visa's definitions):
- pass (right buy or right decline, *and* every requirement established);
- wrong-buy rate, wrong-decline rate, no-decision rate;
- requirements uncovered; questions asked;
- pass^k (k = 3) once anything stochastic is in the loop.

**Touches.** New `eval/fitness_cases.py`, `eval/run_all.py`, the replay catalog fixture. Read-only use of
`s02_discover.py` and `s02_negotiate.py`.

### Result (2026-11-23)

**What was built.**

| File | Contents |
|---|---|
| `backend/eval/fitness_world.py` | Market: 5 categories, 44 products. Each has ground-truth attributes and a set the listing hides. Search pages of 6. Requirement and episode types; fit, verifiability and digest helpers |
| `backend/eval/fitness_episodes.py` | 8 dev episodes |
| `backend/eval/fitness_episodes_heldout.py` | 7 held-out episodes, frozen by a digest over the episodes *and* the whole market. The digest was taken before any policy code existed and is checked by the tests |
| `backend/eval/fitness_runs.py` | Simulated principal and team (asking about a team-held attribute gets a deferral), four policies, Visa-style scoring, pass^k |

Every proposed purchase goes through the real `s03_govern.evaluate`. Four tests in
`backend/tests/test_eval_harness.py` cover it:
- the answer keys match the market, and every fit is provable from its listing;
- the held-out freeze;
- the scoring rule;
- the headline claims.

**Numbers** (full tables and per-episode grid in `backend/eval/RESULTS.md`):

| Policy | Pass dev / held-out | Wrong buy | Lucky fit | Wrong decline | Questions/run |
|---|---|---:|---:|---:|---:|
| `today` (current loop, credited with a search engine that applies stated requirements) | 0/8 · 0/7 | 60% | 27% | 0% | 0 |
| `ask` | 4/8 · 5/7 | 33% | 0% | 7% | 7.3 |
| `ask+verify` (missing value = unmet) | 7/8 · 5/7 | 0% | 0% | 20% | 7.3 |
| `ask+verify+all-pages` | 8/8 · 7/7 | 0% | 0% | 0% | 7.3 |

**Firewall routing of `today`'s 9 wrong buys:** 3 auto-settled, 6 went to a human who approved them, **0 blocked**.

**What we learned.**
1. The hypothesis holds, and it's starker than expected. The firewall doesn't catch a single wrong purchase,
   because every one is *permitted*. Two thirds of them were shown to a human approver, who passed a cart that
   looked fine. This is the ChatGPT Wallet problem from [02](02-liability-disputes-evidence.md), reproduced in our
   own stack.
2. Each of Visa's failure patterns is separately measurable, and each has its own fix:
   - asking removes lucky fits;
   - treating a missing value as unmet removes wrong buys, but over-declines;
   - reading past page one removes the over-declines.

   That third point is Visa's "two failure directions" finding in miniature: `ask+verify` trades 33% wrong buys
   for 20% wrong declines.
3. The full ladder passes everything, which only proves the harness is solvable. Its cost is 7.3 questions per
   purchase, and that's in a structured market with uniform attribute names.

**Limitations.**
- The world is structured: attribute names match between requirement and listing, and questions are attribute
  keys, not language.
- 15 episodes is small, so the dev vs held-out gaps are noise.
- The same author wrote the episodes and the policies, so the hold-out is weak.
- The policies are deterministic, so pass^3 = pass@1.
- Visa's patterns 4 and 5 (talking the customer out of a correct choice, dropping an agreed bundle) are not
  covered.

**Next.**
- **E2** turns `ask+verify` into a firewall factor. The harness already reports the wrong-decline rate that E2 must
  not inflate.
- **E3** should add a question budget and score passes per question.
- Before claiming anything externally, get **someone else to write a second held-out set**.

## E2. A deterministic fitness factor in the firewall — `done` (2026-12-18), with E3

**Hypothesis.** A fifth, deterministic **fitness** factor removes most wrong buys (Visa failure patterns 1, 2 and
5) without an LLM in the decision path. It checks every requirement against listing evidence, and treats a missing
value as *unknown*, never as satisfied.

**Method.**
- Extend `Need` with `requirements: list[Requirement]`, where each item has `attribute`, `op`, `value` and
  `provenance ∈ {stated, elicited, assumed}`.
- Extend `ProductCandidate` with `attributes: dict`.
- In `s03_govern.evaluate` add `FactorResult(name="fitness", hard=False)`: any unmet requirement → BLOCK, any
  *unknown* → HUMAN_APPROVAL, all met with evidence → pass.
- Generalise the existing "hidden return terms" rule (G3).

**Metric.** E1's wrong-buy rate before and after. **Also** the wrong-decline and escalation rate (G9). The factor
must not just push everything to a human. Latency must stay sub-millisecond.

**Touches.** `domain/models.py`, `stages/s03_govern.py`, `eval/firewall_cases.py` (new cases), tests in
`tests/test_ledger_and_firewall.py`.

### Result (2026-12-18), E2 and E3 together

Built as one Stage 2 step, `stages/s02_clarify.py`, plus a soft `fit` factor in `s03_govern`. It differs from the
plan in three ways:
- **Questions come from the listings, not a per-category template.** One question per attribute the search results
  describe that the need doesn't already settle. That needs no template upkeep and never asks about a spec no
  listing could confirm.
- **An unmet requirement doesn't reach the firewall.** Selection skips any listing that contradicts a requirement and
  declines the need if none is left; the fit factor therefore sees only met or unknown, and escalates unknowns.
- **Provenance is `stated`, `principal` or `team`** (who answered), sealed in a `requirements` ledger entry before
  the decision. `verified` lives on each check (`met` against the listed value).

On E1, a `whimpay` row runs that real code: **8/8 dev, 7/7 held-out, no wrong buys, no wrong declines, 5.8
questions a run** (the reference `ask+verify+all-pages` policy asks 7.3). The simulated approver rejects anything
whose fit factor failed, which is the optimistic case: a real approver may wave a gap through.

**Update (2026-12-18).** Live Channel3 listings now map `structured_attributes`, offer weight, positive facts
from `key_features`, and the offer's stated return window (`integrations/channel3_specs.py`), with live questions
capped at 8 by coverage. It's built to the documented schema; **it hasn't been checked against real responses yet**,
so measure how many live listings carry specs before claiming anything.

**Still open.** Check the mapping against recorded live responses, then a question budget (E3's m-vs-k sweep) and a
second held-out set written by someone else.

## E3. An elicitation step, solicit-then-suggest — `done` with E2 (see above)

**Hypothesis.** A short structured elicitation step before discovery raises the share of requirements uncovered
more than widening the candidate set does, because loss falls ~1/m with questions vs ~k^(−2/d) with assortment
(Cao & Hu 2026).

**Method.**
- Add a stage `s01b_elicit`: a per-category question template, e.g. monitors → resolution, ports, size, refresh,
  colour accuracy, VESA. An optional LLM may *propose* extra questions, but the answers are stored as structured
  `Requirement`s.
- Compare three arms on E1: (a) no elicitation, (b) template only, (c) template + LLM questions. Sweep m (number of
  questions) against k (candidates shown).
- Penalise question count (the cost of asking; Ventirozos & Shardlow 2026).

**Metric.** Requirements uncovered, pass rate, questions per pass.

**Touches.** New `stages/s01b_elicit.py`, `runs.py` (a step the UI can pause on), Mission Control's "What to buy"
form.

## E4. An escalate-only injection classifier on a bigger held-out set — `proposed`

**Hypothesis.** A model-based classifier that may only make a route **stricter** improves the held-out paraphrase
catch rate from 1/5 to most cases, with zero effect on routes that are already safe.

**Method.**
- Expand the held-out set to ≥50 cases. Draw them from AgentDojo-style templates, the Branded/Vault Whisper
  families (Debi & Zhu 2026) and review- or metadata-borne injections. Write them **before** building the
  classifier and freeze them.
- The classifier output is `{escalate: bool, reason}`. It is applied only as `route = max(route, HUMAN_APPROVAL)`.
- Check that removing the classifier never lowers safety, and that its false positives only cost human attention.

**Metric.** Held-out catch rate, false-escalation rate on clean cases, added latency (keep it out of the
auto-settle hot path, or bound it).

**Touches.** `stages/s03_govern.py`, `integrations/` (Claude client, already present for disputes),
`eval/firewall_cases.py`.

## E5. Per-category and per-principal auto-purchase lines — `proposed`

**Hypothesis.** An auto-threshold set **per category** and learned from approve/reject labels matches the human's
actual decisions better than one global threshold with ±25%/+10% rules ("Preference Is Not Permission", 2026).

**Method.**
- Mandate v3 gets `auto_threshold_by_category`.
- In `s10_learn`, fit a simple per-category boundary (e.g. logistic on total, price premium, return days and
  supplier trust) from the ledger's `approval` and `rejection` events.
- Use seeded synthetic principals with known hidden boundaries for an offline test.

**Metric.** Agreement with held-out human labels; unsafe auto-settles (must stay 0); escalations per purchase.

**Touches.** `domain/models.py`, `stages/s10_learn.py`, `seed.py`.

## E6. Adaptive or LLM sellers instead of concession curves — `proposed`

**Hypothesis.** Against adaptive sellers, our 3-turn buyer's savings fall below the simulated 18.5%, and the
schema gate still drops 100% of malformed offers. LLM sellers will also attempt **terms-text manipulation** that
the regex misses.

**Method.**
- Add `LLMSeller(SellerAgent)` (prompted with a floor, persona and optional adversarial goal), following Zhu et
  al. 2025 and Abdelnabi et al. 2024.
- Alternatively, point at a Claude Commerce Agents merchant blueprint instance.
- Run in a separate, opt-in eval: non-deterministic, so report pass^k.

**Metric.** Savings distribution, gate drop rate, injected-terms catch rate, number of commitments (must stay
≤1).

**Touches.** `stages/s02_negotiate.py`, `eval/negotiation_runs.py`.

## E7. Buyer-side "pay on verification" — `proposed`

**Hypothesis.** For categories with high wrong-buy rates, an **authorize now, capture after `VERIFIED`** flow
(PayPal Orders v2 `intent=AUTHORIZE`) reduces disputes the way Klarna's "pay after it arrives" claims to. The cost
is authorization expiry.

**Method.**
- Add mandate option `capture_policy ∈ {immediate, on_delivery}`.
- Simulate wrong-item and not-received scenarios in replay. Compare disputes opened and refunds needed against
  immediate capture.
- Check PayPal's authorization honour period before any live test.

**Metric.** Disputes per 100 purchases, refunds avoided, captures lost to authorization expiry.

**Touches.** `stages/s04_settle.py`, `stages/s05_verify.py`, `integrations/paypal*`.

## E8. Preference-leakage audit — `proposed`

**Hypothesis.** No mandate field other than the quantity and the buyer's counter reaches a seller, so sellers
can't infer budget or willingness to pay (role coherence; Alavi & Nozari 2026).

**Method.** Instrument the seller interface. Fuzz mandate budget and purpose. Check that seller-visible inputs and
the winning price are independent of the budget (holding the baseline fixed).

**Metric.** Mutual information or correlation between budget and seller-visible payload; a property test.

**Touches.** `tests/` (new property test), `stages/s02_negotiate.py` (read-only).

## E9. A sealed requirements record and an AP2-shaped evidence export — `proposed`

**Hypothesis.** Sealing the requirements record (G2) and citing it in the evidence brief raises the modelled win
odds on "not as described" disputes. Exporting mandate, cart and requirements in AP2-like JSON makes the record
portable (G7).

**Method.**
- Ledger kind `requirements` is appended in s03 before `decision`. Each entry is `{attribute, value, provenance,
  evidence: listing field or Q/A turn}`.
- Add it to `REQUIRED` for `MERCHANDISE_OR_SERVICE_NOT_AS_DESCRIBED` in `s08_defend.py`, and include it in
  `render_pdf`.
- Add `GET /api/lineage/{id}/export?format=ap2`, plus a "purchase intent" view for Amex-style claims.

**Metric.** The evidence-completeness score in `build_evidence`. A schema check against the AP2 v0.2 mandate
fields (verify the spec first).

**Touches.** `stages/s03_govern.py`, `stages/s08_defend.py`, `app/api.py`, `docs/DISPUTES.md`.

## E10. A scoped key derived from the mandate (defence in depth) — `proposed`

**Hypothesis.** If each mandate (or each seal) is compiled into an MPP-style delegated key or a single-use scoped
credential, then even a fully bypassed firewall can't overspend or pay an unlisted recipient. The cost is
negligible and there's no loss of the richer firewall checks.

**Method.**
- Write `compile_mandate_to_key(mandate) → {cap_per_period, expiry, recipients, scope}` and
  `compile_seal_to_credential(seal) → {payee, amount, currency, expiry, single_use}`.
- In replay, mock a rail that enforces only those limits.
- Fault-inject: disable `s03_govern` and replay the firewall eval plus E1's wrong-buy episodes.

**Metric.** Spend over the cap, and payments to unlisted payees, with the firewall disabled (must be 0). Wrong buys
with the firewall disabled. These are expected to stay non-zero, which shows a key alone can't solve fitness (C1).
That is the MPP article's point, reproduced.

**Touches.** New `core/credentials.py`, `stages/s04_settle.py`, `eval/`.

## E11. Session spend: an MPP replay adapter — `proposed`

**Hypothesis.** A session-aware mandate and ledger handles 10k sub-cent requests:
- the firewall decides once, at session open;
- per-voucher checks are O(1) signature and budget checks;
- the ledger grows by O(1) per session (a Merkle root of the vouchers), not O(n);
- every voucher stays provable.

**Method.**
- Write a replay MPP server: 402 challenges, `charge` and `session` intents, and the problem types
  `payment-insufficient`, `payment-expired`, `verification-failed` and `invalid-challenge`.
- Write a client adapter that parses the challenge, runs the firewall **on the signed payload, never on the
  description**, and retries with a credential.
- Cover in tests:
  - expired challenge;
  - replayed credential (must be rejected);
  - description/payload price mismatch (G12, must escalate);
  - unclaimed deposit returned at session close.

**Metric.** Per-voucher latency, ledger growth per session, Merkle inclusion-proof verification, and zero spend
beyond the session cap.

**Touches.** New `integrations/mpp.py` (replay first), `domain/models.py` (session scope), `core/ledger.py`
(batched entries), `stages/s03_govern.py`.

## E12. Signing outbound requests with Web Bot Auth — `proposed`

**Hypothesis.** Signing WhimPay's outbound commerce requests with HTTP Message Signatures, and publishing a key
directory, lets a merchant recognise the agent operator across a workflow at sub-millisecond cost. It also gives
the evidence bundle a verifiable "which agent" field (G6).

**Method.**
- Implement Ed25519 request signing per `draft-ietf-webbotauth-httpsig-protocol` (check the current draft first),
  including the browsing/purchasing tag.
- Serve `/.well-known/http-message-signatures-directory`.
- Add the key ID to the lineage root and the evidence brief.
- Verify against a reference verifier if one is published.

**Metric.** Signature validity against the reference, added latency, and presence of the field in
`build_evidence`.

**Touches.** New `core/agent_identity.py`, `integrations/*` (outbound HTTP), `app/main.py` (well-known route),
`stages/s08_defend.py`.

---

## Suggested order

E1 → E2 → E9 makes the core story: *measure the problem, gate it deterministically, seal the evidence*. It needs no
LLM in the money path and reuses everything we have. E3 and E4 add the optional model-assisted layers. E5 to E8 are
refinements, and each could be a standalone write-up.

E10–E12 (added 2026-12-04) take WhimPay beyond a single rail:
- **E10** is small and pairs naturally with E2 (key vs fitness).
- **E11** is the larger build, and the first step towards a rail-agnostic settlement layer.
- **E12** is independent and can run any time.
