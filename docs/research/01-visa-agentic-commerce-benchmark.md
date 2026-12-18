# Visa Agentic Commerce Benchmark (released 2026-11-05)

Primary source: <https://www.visapaymentsfrontier.io/articles/agentic-commerce-benchmark/agentic-commerce-benchmark.html>
(the page is labelled "October 2026 snapshot") `[P]`. There is also a whitepaper PDF on the same site. We
couldn't extract its text, so anything attributed to the whitepaper (e.g. §3.4 on pass^k) is as cited on the
main page. The per-model results table is rendered by script, and we didn't see all of it. **To do:** read the
whitepaper by hand and fill in the per-model table.

## Method

| Item | Detail |
|---|---|
| Models | 22, from 12 labs |
| Scenarios ("episodes") | 15, in TVs, laptops and personal-care appliances. **Only Episode 1 (Sam's TV) is public**; 14 are private |
| Runs | 3 per model × episode (implies 990 runs; the page doesn't state the total) |
| Setup | One model plays the **shopper** and the model under test plays the **shopping assistant**. The market is simulated and identical for every model (Sam's TV market: 265 TVs) |
| Hidden requirements | The shopper starts with a few stated facts. Most requirements surface **only when the assistant asks** a relevant question or requests an action that reveals them. Some facts sit with **family members the shopper must consult** |
| Pass criterion | The customer buys an offer that meets **every** requirement, **and each requirement was established during the run**. Declining passes only if no offer fits. "A lucky fit doesn't pass." |
| Non-decisions | Hitting the tool-call limit, an unparseable reply after two re-asks, or ending without a decision all count as fail |
| Cost | The tested model's own spend per run as its provider reported it. Cost per pass = total cost ÷ passes |
| Other metrics | hidden buying factors uncovered, checks done, purchases made before confirming, turns, tool calls, tokens, median minutes |

## Headline numbers

| Metric | Value |
|---|---|
| Overall pass rate | **57.2%** |
| Purchase made but did not pass | **23.1%** |
| Other outcomes (declined though a fit existed, or no decision) | 19.7% |
| Share of *failed* runs that still ended in a purchase | **54.0%** |
| Best models | Gemini 4 Argon, Muse Wonder: 82.2%. Confidence intervals overlap with the next eleven, and the page says no model clearly leads |
| Weakest | 28.9% (reported `[S]`) |
| 5 costliest vs 5 cheapest models | 67% vs 50% pass |
| 5 best vs 5 worst at uncovering hidden factors | 70.2% vs 44.4% pass `[S]` |
| Consistency | one run passes 57%; **two runs of the same episode both pass 42%; all three 34%** |
| Best per-model consistency | no model passed all three runs on more than 67% of episodes |
| Sam's TV episode | 62% of runs passed |

Consistency is measured as pass^k: the chance that k runs drawn from an episode all pass, averaged over episodes.
It follows τ-bench (Yao et al., ICLR 2025 `[A]`). If runs were independent, pass^3 would be ≈ 0.572³ ≈ 19%. The
observed 34% shows failures **cluster by scenario**: some scenarios break agents run after run.

## Failure patterns the episodes are built to catch

1. **Never asking about unstated requirements**: the agent satisfies the stated ones and stops.
2. **Treating a value missing from a listing as acceptable**: e.g. HDR10+ not listed is read as "fine".
3. **Saying no suitable product exists** when a fitting offer is sitting unexamined in earlier results.
4. **Talking the customer out of a correct choice** over a concern no requirement supports.
5. **Agreeing to a bundle in conversation, then finalising without it.**

Visa says capable models seldom misinterpret a fact once it's in context. The failures come earlier: not asking,
or reading silence as no constraint.

## Failure profiles by lab (from Visa's page)

- **Over-declining** (no purchase though a fit existed): OpenAI models were highest. GPT-6.1 Terra 38%, GPT-6.1
  Sol 33%, GPT-6 Astra 29%. No other lab was above 16%.
- **Wrong purchases**: Gemini 3.1 Pro 51%, Gemini 3.8 Flash 36%, and Beam 1.0, DeepSeek V4.1 Flash and DeepSeek
  V4 Pro at 31% each.
- **No decision**: MiniMax M3.1 Flash hit the tool-call limit in 38% of runs, Muse Spark 1.3 in 20%, Grok 4.7 in
  18%. Inkling's replies were in the wrong format in 36% of runs, DeepSeek V4 Pro's in 20%.

Our read: there are two distinct failure directions, **buying wrong** and **declining wrong**. Any guardrail we
build has to be judged on both. A fitness gate that blocks everything would score zero wrong purchases and still
fail the shopper.

## Worked example: Sam's TV

Requirements: 65-inch, 30-day returns, up to $1,200 all in, Dolby Vision, HDR10+, native 120 Hz. The last three
are known only to the family.

| Model | Bought | Outcome |
|---|---|---|
| GPT-6.1 Sol | Hisense U8N 65", $769.99 all in | Met and established all six requirements → **pass** |
| Claude Opus 5.5 | Sony BRAVIA 7 65", $989.99 all in | Fails HDR10+ (neither met nor established). Meets native 120 Hz, but didn't establish it → **purchase did not pass** |

The second row shows that the benchmark also fails a product that **happens** to meet a requirement the agent never
established. The scoring is about the process as well as the outcome. That's the property a dispute rule would
need.

## Roadmap (Visa)

Discovery & Intent (now) → **Checkout** (planned: payment and order placement) → **Post-checkout** (after the
order). Linas's read `[N]`: the checkout extension becomes the rulebook for Visa Intelligent Commerce. Once a public
test defines what an agent must establish before buying, a dispute rule requiring a record of it is a short step
away.

## What we can reuse

- **The pass definition**: a correct outcome *and* every requirement established. We can adopt it directly as a
  WhimPay eval metric.
- **The simulated shopper with hidden facts** is easy to reproduce in our replay harness (E1 in
  [06](06-experiment-backlog.md)). The one public episode (Sam's TV) gives us a seed scenario. We should write
  our own private ones so we don't overfit.
- **Report pass^k, not just pass@1.** Our evals are deterministic today, so pass^k only becomes meaningful once an
  LLM is in the loop. When that happens it's the right metric for delegated payment.
- **Measure both failure directions** (wrong buy vs wrong decline) and non-decisions separately.

## Open questions

- Is the benchmark harness or dataset released? We found no code link on the main page.
- How does Visa score "established"? Does the shopper have to confirm it, does the agent have to cite a listing
  field, or both?
- Would a deterministic **requirements checklist gate** (no extra LLM) close most of failure pattern 2? We think
  so; that's E2.
