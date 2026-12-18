"""Run every evaluation and write eval/RESULTS.md, the table that goes in the README.

python -m eval.run_all
"""

from datetime import UTC, datetime
from pathlib import Path

from . import firewall_cases, fitness_runs, idempotency_runs, negotiation_runs

OUT = Path(__file__).with_name("RESULTS.md")


def main() -> str:
    fw, neg, idem = firewall_cases.run(), negotiation_runs.run(), idempotency_runs.run()
    fit = fitness_runs.run()
    today = fit["summary"]["today"]["by_split"]["all"]
    n_eps = today["episodes"]
    held_out = fw["by_group"]["prompt injection (paraphrased, held-out)"]["correct"]
    md = f"""# Evaluation results

Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `python -m eval.run_all` from `backend/`. Everything runs offline against
the deterministic replay gateway and simulated sellers, with fixed seeds, so the numbers reproduce exactly.

## Mandate firewall: {fw["scenarios"]} scenarios

{firewall_cases.table(fw)}

Decision latency: p50 {fw["p50_ms"]} ms, worst {fw["max_ms"]} ms (deterministic, no LLM in the path).

Every over-budget, over-cap, non-refundable, off-allowlist, review-first and directly phrased injection scenario was
routed as intended. **The weak spot is paraphrased prompt injection.** The injection tripwire is a regular-expression
list; on the 3 paraphrases it was hardened against it catches all 3, but on 5 paraphrases written beforehand and never
used to tune it, it catches {held_out} of 5. That is the honest estimate of how it generalises. It is a
tripwire, not the safeguard: seller text never changes a route except to block it, so a phrasing that slips through
can only auto-settle a purchase that independently passes all four factors (an allowlisted vendor and category,
return terms, price against baseline, budget and cap). A model-based classifier that may only escalate is the next step.

## Negotiation: {neg["runs"]} seeded runs, varied seller parameters

{negotiation_runs.table(neg)}

The sellers are deterministic concession policies, not merchants or LLMs, so the savings figure measures the buyer's
strategy against simulated curves and moves with the parameters chosen (here: floors at 70 to 95% of list). What it
does verify independently of those parameters is the gate: no misbehaving seller (non-numeric price, extra fields,
a price walked back up, wrong quantity) survived to win, and no run committed to more than one seller.

## Idempotency: {idem["retries"]} attempts per operation

{idempotency_runs.table(idem)}

The replay gateway reproduces PayPal's `PayPal-Request-Id` behaviour (a repeated id returns the original result).
The request ids are derived from the lineage, so a retry of the same operation always repeats the same id. A different
logical operation still goes through: {"yes" if idem["distinct_operation_allowed"] else "NO"}.

## Fitness: does the agent buy the right thing? {n_eps} episodes, {fit["runs"]} runs each

Experiment E1 in `docs/research/06-experiment-backlog.md`, modelled on Visa's Agentic Commerce Benchmark
(2026-11-05). A simulated principal holds requirements, most of them hidden until the agent asks; some sit with a
team the principal defers to. Some listings leave out attribute values, and some fitting offers are only on the second
page of results. A run passes only if the outcome is right **and** every requirement was established: uncovered
during the run and, for a purchase, confirmed by the listing. A fitting product bought without that is a "lucky fit"
and fails, as in Visa's benchmark. Every proposed purchase then goes through the real Stage 3 firewall; a purchase
routed to a person is approved by a simulated approver who, like a real one, sees only the cart.

{fitness_runs.table(fit)}

Where the wrong purchases went at the firewall (episodes):

{fitness_runs.routes(fit)}

**WhimPay's current loop (`today`) passes no episode, by construction:** the `Need` model has no requirements and the
loop never asks, so no hidden requirement can be established. The number that matters is what it then does: it buys
the wrong product in {today["wrong_buy"] // fit["runs"]} of {n_eps} episodes and a product that only happens to fit in
{today["lucky_fit"] // fit["runs"]}. The firewall blocked none of the wrong purchases. It is built to check permission
(warrant, reversibility, price, budget), and every wrong purchase was permitted; the ones over the auto-approve line went
to a person, who approved a cart that looked fine. `today` is credited with a search engine that applies the stated
requirements, which the real code does not have, so this is the generous estimate.

The other rows are reference policies, each adding one behaviour Visa found missing. Asking about every attribute
uncovers every requirement but still buys wrong when a listing leaves the deciding value out. Treating a missing value
as unmet removes the wrong purchases but declines when the only fit is on page two. Reading every page closes that.
The last policy passing everything says the harness is solvable, not that the problem is solved: the market is
structured, every listing uses the same attribute names, and it asks the principal
{fit["summary"]["ask+verify+all-pages"]["by_split"]["all"]["questions_per_run"]:.1f} questions per purchase. Real
listings are free text, and asking that much has a cost. The policies are deterministic, so the three runs agree and
pass^3 equals the pass rate; pass^k becomes informative once a model is in the loop.

The held-out episodes were written before any policy code and are frozen by a digest that the tests check. The same
author wrote them, the dev episodes and the policies in one session, so this is a weak hold-out. With 8 and 7 episodes,
the dev/held-out difference for `ask` is noise.

{fitness_runs.grid(fit)}
"""
    OUT.write_text(md)
    return md


if __name__ == "__main__":
    print(main())
