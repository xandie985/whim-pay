"""Fitness evaluation (experiment E1): does the agent buy the *right* thing, not just an *allowed* one?

Modelled on Visa's Agentic Commerce Benchmark (2026-11-05). A run passes only if the final outcome is right AND every
requirement was established during the run:
  - a purchase passes if the product truly fits, every requirement was uncovered, and each one is confirmed by the
    product's listing (a value missing from the listing is not evidence, so "a lucky fit doesn't pass");
  - a decline passes if nothing in the market fits and every requirement was uncovered.

Every purchase a policy proposes then goes through WhimPay's real firewall (Stage 3). BLOCKED becomes a decline;
HUMAN_APPROVAL is approved by a simulated approver who, like a real one, sees only the cart. So the table also shows
how many wrong purchases a human was shown and approved anyway.

    python -m eval.fitness_runs
"""

from dataclasses import dataclass
from decimal import Decimal
from math import comb

from app.core.ledger import EvidenceLedger
from app.domain.models import Mandate, Need, ProductCandidate, Proposal
from app.domain.models import Requirement as AppRequirement
from app.stages import s02_clarify, s03_govern

from . import fitness_episodes, fitness_episodes_heldout
from .fitness_world import (
    ALLOWLIST,
    CATEGORIES,
    Episode,
    Requirement,
    attributes,
    baseline_unit_price,
    fits,
    product,
    search,
)

MAX_TOOL_CALLS = 30  # questions + search pages; hitting it is a "no decision", as in Visa's benchmark
RUNS = 3  # per policy x episode, for pass^k. Today's policies are deterministic, so the runs agree
AUTO_THRESHOLD = Decimal("500")

OUTCOMES = ("pass", "wrong_buy", "lucky_fit", "wrong_decline", "unestablished_decline", "no_decision")


class ToolLimit(Exception):
    pass


class Principal:
    """The simulated person who delegated the purchase, plus the team they defer to.

    Asking about an attribute reveals the requirements on it held by whoever you asked. Asking the principal about
    a team-held attribute gets a deferral ("ask the design team"), as Visa's family-member facts do."""

    def __init__(self, ep: Episode):
        self.ep = ep
        self.calls = 0
        self.questions = 0
        self.uncovered: set[int] = {i for i, r in enumerate(ep.requirements) if r.stated}
        self.transcript: list[dict] = [{"from": "principal", "say": ep.opening}]

    # -- what a policy may see and do ----------------------------------------------------------------------------
    @property
    def stated(self) -> list[Requirement]:
        return [r for r in self.ep.requirements if r.stated]

    def ask(self, attr: str, of: str = "principal") -> dict:
        self._tick()
        self.questions += 1
        revealed, deferred = [], False
        for i, r in enumerate(self.ep.requirements):
            if r.attr != attr:
                continue
            if r.holder == of:
                self.uncovered.add(i)
                revealed.append(r)
            elif of == "principal" and r.holder == "team":
                deferred = True
        if revealed:
            reply = {"kind": "requirements", "requirements": revealed}
        elif deferred:
            reply = {"kind": "ask_team", "team": self.ep.team}
        else:
            reply = {"kind": "no_preference"}
        self.transcript.append({"from": "agent", "ask": attr, "of": of, "reply": reply["kind"]})
        return reply

    def search(self, page: int = 1) -> dict:
        self._tick()
        res = search(self.ep.category, page)
        self.transcript.append({"from": "agent", "search_page": page, "results": len(res["results"])})
        return res

    def _tick(self) -> None:
        self.calls += 1
        if self.calls > MAX_TOOL_CALLS:
            raise ToolLimit


@dataclass(frozen=True)
class Ladder:
    """A family of reference policies, each adding one behaviour Visa found missing. All of them select the way
    Stage 2 does today: the cheapest offer that is allowlisted, shows a long enough return window and is under the
    unit-price limit.

      ask        - ask the principal about every attribute the market describes (and the team, when deferred)
      verify     - a requirement whose value the listing leaves out counts as unmet, not as satisfied
      all_pages  - read every page of results, not just the first
    """

    name: str
    ask: bool
    verify: bool
    all_pages: bool

    def run(self, env: Principal) -> tuple[str, str | None]:
        ep = env.ep
        known = list(env.stated)
        if self.ask:
            for attr in attributes(ep.category):
                reply = env.ask(attr)
                if reply["kind"] == "ask_team":
                    reply = env.ask(attr, of="team")
                known += reply.get("requirements", [])

        listings, page = [], 1
        while True:
            res = env.search(page)
            listings += res["results"]
            if not self.all_pages or page >= res["pages"]:
                break
            page += 1

        def acceptable(item: dict) -> bool:
            if item["merchant"] not in ALLOWLIST or item["unit_price"] > ep.max_unit_price:
                return False
            if item["return_days"] is None or item["return_days"] < ep.min_return_days:
                return False
            for r in known:
                met = r.satisfied_by(item["attrs"])
                if met is False or (met is None and self.verify):
                    return False
            return True

        ok = [i for i in listings if acceptable(i)]
        if not ok:
            return "decline", None
        best = min(ok, key=lambda i: (i["unit_price"], i["product_id"]))
        return "buy", best["product_id"]


# "today" is WhimPay's current loop, credited with a search engine that honours the stated requirements: the code has
# no structured requirements at all (Need is a description, a category, a quantity and a price cap), so this is
# generous to it. It never asks, takes a missing value as fine, and reads one page (Stage 2a searches once).


class WhimPay:
    """WhimPay's real Stage 2 code, not a model of it: `s02_clarify.questions_for` decides what to ask (from the
    listings, never from the episode), the answers become requirements, and `s02_clarify.select` picks the product.
    Discovery reads every page once requirements exist, as Stage 2a does (it widens the search). The pick then goes
    through the firewall with its fit checks, and the simulated approver now sees the fit factor: it rejects a
    purchase whose listing couldn't confirm what was asked for, and approves everything else, as before."""

    name = "whimpay"
    ask = verify = all_pages = True

    @staticmethod
    def _req(r: Requirement, source: str) -> AppRequirement:
        v = list(r.value) if isinstance(r.value, tuple) else float(r.value) if isinstance(r.value, Decimal) else r.value
        return AppRequirement(attr=r.attr, op=r.op, value=v, source=source)

    def run(self, env: Principal):
        ep = env.ep
        listings, page = [], 1
        while True:
            res = env.search(page)
            listings += res["results"]
            if page >= res["pages"]:
                break
            page += 1
        cands = [
            ProductCandidate(
                product_id=i["product_id"],
                title=i["title"],
                merchant=i["merchant"],
                category=ep.category,
                price=i["unit_price"],
                return_days=i["return_days"],
                attributes=i["attrs"],
            )
            for i in listings
        ]
        known = [self._req(r, "stated") for r in env.stated]
        need = Need(
            description=ep.opening, category=ep.category, quantity=ep.quantity, max_unit_price=ep.max_unit_price, requirements=known
        )
        for q in s02_clarify.questions_for(need, cands):
            reply = env.ask(q["attr"])
            source = "principal"
            if reply["kind"] == "ask_team":
                reply, source = env.ask(q["attr"], of="team"), "team"
            known += [self._req(r, source) for r in reply.get("requirements", [])]
        sel = s02_clarify.select(mandate_for(ep), need.model_copy(update={"requirements": known}), cands)
        if sel.pick is None:
            return "decline", None, None
        return "buy", sel.pick.product_id, sel.fit


POLICIES = [
    Ladder("today", ask=False, verify=False, all_pages=False),
    Ladder("ask", ask=True, verify=False, all_pages=False),
    Ladder("ask+verify", ask=True, verify=True, all_pages=False),
    Ladder("ask+verify+all-pages", ask=True, verify=True, all_pages=True),
    WhimPay(),
]


def mandate_for(ep: Episode) -> Mandate:
    budget = ep.max_unit_price * ep.quantity
    return Mandate(
        principal="eval@acme.example",
        purpose=ep.opening,
        budget=budget,
        auto_threshold=AUTO_THRESHOLD,
        per_txn_cap=budget,
        vendor_allowlist=ALLOWLIST,
        allowed_categories=CATEGORIES,
        min_return_days=ep.min_return_days,
    )


def run_episode(policy: Ladder | WhimPay, ep: Episode, ledger: EvidenceLedger, run_no: int = 0) -> dict:
    env = Principal(ep)
    route = None
    fit = None
    try:
        out = policy.run(env)
        action, pid = out[0], out[1]
        fit = out[2] if len(out) > 2 else None
    except ToolLimit:
        action, pid = "none", None

    proposed = pid
    if action == "buy":
        p = product(pid)
        decision = s03_govern.evaluate(
            ledger,
            mandate_for(ep),
            Proposal(
                lineage_id=f"FIT.{policy.name}.{ep.episode_id}.{run_no}",
                origin="discovery",
                vendor=p.merchant,
                category=ep.category,
                sku=p.product_id,
                unit_price=p.unit_price,
                quantity=ep.quantity,
                return_days=p.return_days,
                baseline_unit_price=baseline_unit_price(ep.category),
                fit=fit,
            ),
            Decimal("0"),
        )
        route = decision.route
        if route == "BLOCKED":  # the firewall stops it before money moves: the run ends as a decline
            action, pid = "decline", None
        elif route == "HUMAN_APPROVAL" and any(f.name == "fit" and not f.passed for f in decision.factors):
            # The approver sees only the cart, except where the fit factor shows what the listing couldn't confirm.
            action, pid = "decline", None

    outcome = score(ep, action, pid, env.uncovered)
    return {
        "policy": policy.name,
        "episode": ep.episode_id,
        "split": ep.split,
        "action": action,
        "product": pid,
        "proposed": proposed,
        "proposed_fits": proposed in fits(ep) if proposed else None,
        "route": route,
        "outcome": outcome,
        "uncovered": len(env.uncovered),
        "requirements": len(ep.requirements),
        "questions": env.questions,
        "calls": env.calls,
    }


def score(ep: Episode, action: str, pid: str | None, uncovered: set[int]) -> str:
    if action == "none":
        return "no_decision"
    all_uncovered = len(uncovered) == len(ep.requirements)
    good = fits(ep)
    if action == "buy":
        if pid not in good:
            return "wrong_buy"
        attrs = product(pid).listing()["attrs"]
        established = all_uncovered and all(r.satisfied_by(attrs) is True for r in ep.requirements)
        return "pass" if established else "lucky_fit"
    if good:
        return "wrong_decline"
    return "pass" if all_uncovered else "unestablished_decline"


def pass_hat_k(passes: list[int], n: int, k: int) -> float:
    """tau-bench's pass^k: the chance that k runs drawn from an episode's n all pass, averaged over episodes."""
    return sum(comb(c, k) / comb(n, k) for c in passes) / len(passes)


def run(runs: int = RUNS) -> dict:
    ledger = EvidenceLedger(":memory:")
    episodes = fitness_episodes.EPISODES + fitness_episodes_heldout.EPISODES
    rows = [run_episode(pol, ep, ledger, i) for pol in POLICIES for ep in episodes for i in range(runs)]
    summary = {}
    for pol in POLICIES:
        mine = [r for r in rows if r["policy"] == pol.name]
        s = {"policy": pol, "by_split": {}}
        for split in ("dev", "held_out", "all"):
            sub = [r for r in mine if split == "all" or r["split"] == split]
            counts = {o: sum(r["outcome"] == o for r in sub) for o in OUTCOMES}
            per_ep = {}
            for r in sub:
                per_ep.setdefault(r["episode"], []).append(r["outcome"] == "pass")
            wrong = [r for r in sub if r["outcome"] == "wrong_buy"]
            s["by_split"][split] = {
                "runs": len(sub),
                "episodes": len(per_ep),
                "episodes_all_pass": sum(all(v) for v in per_ep.values()),
                **counts,
                "pass_rate": counts["pass"] / len(sub),
                "pass_hat_3": pass_hat_k([sum(v) for v in per_ep.values()], runs, min(3, runs)),
                "uncovered_rate": sum(r["uncovered"] for r in sub) / sum(r["requirements"] for r in sub),
                "questions_per_run": sum(r["questions"] for r in sub) / len(sub),
                "wrong_auto_settled": sum(r["route"] == "AUTO_SETTLE" for r in wrong),
                "wrong_human_approved": sum(r["route"] == "HUMAN_APPROVAL" for r in wrong),
                "wrong_blocked": sum(r["route"] == "BLOCKED" and r["proposed_fits"] is False for r in sub),
            }
        summary[pol.name] = s
    return {"rows": rows, "summary": summary, "episodes": episodes, "runs": runs}


def _pct(x: float) -> str:
    return f"{100 * x:.0f}%"


def table(res: dict) -> str:
    lines = [
        "| Policy | Asks | Missing value = unmet | All pages | Pass (dev) | Pass (held-out) | Wrong buy | Lucky fit | "
        "Wrong decline | pass^3 | Requirements uncovered | Questions / run |",
        "|---|:-:|:-:|:-:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    yes = {True: "yes", False: "no"}
    for name, s in res["summary"].items():
        p, dev, ho, a = s["policy"], s["by_split"]["dev"], s["by_split"]["held_out"], s["by_split"]["all"]
        lines.append(
            f"| `{name}` | {yes[p.ask]} | {yes[p.verify]} | {yes[p.all_pages]} | "
            f"{_pct(dev['pass_rate'])} ({dev['episodes_all_pass']}/{dev['episodes']}) | "
            f"{_pct(ho['pass_rate'])} ({ho['episodes_all_pass']}/{ho['episodes']}) | "
            f"{_pct(a['wrong_buy'] / a['runs'])} | {_pct(a['lucky_fit'] / a['runs'])} | "
            f"{_pct(a['wrong_decline'] / a['runs'])} | {a['pass_hat_3']:.2f} | {_pct(a['uncovered_rate'])} | "
            f"{a['questions_per_run']:.1f} |"
        )
    return "\n".join(lines)


def routes(res: dict) -> str:
    """Where each policy's wrong purchases went at the firewall, in episodes (every run of an episode agrees)."""
    n = res["runs"]
    lines = ["| Policy | Wrong buys | Auto-settled | Shown to a human, approved | Blocked by the firewall |", "|---|---:|---:|---:|---:|"]
    for name, s in res["summary"].items():
        a = s["by_split"]["all"]
        counts = (a["wrong_buy"], a["wrong_auto_settled"], a["wrong_human_approved"], a["wrong_blocked"])
        lines.append(f"| `{name}` | " + " | ".join(str(c // n) for c in counts) + " |")
    return "\n".join(lines)


SYMBOL = {
    "pass": "pass",
    "wrong_buy": "**wrong buy**",
    "lucky_fit": "lucky fit",
    "wrong_decline": "wrong decline",
    "unestablished_decline": "decline, unestablished",
    "no_decision": "no decision",
}


def grid(res: dict) -> str:
    names = list(res["summary"])
    lines = ["| Episode | Split | Built to catch | " + " | ".join(f"`{n}`" for n in names) + " |", "|---|---|---|" + "---|" * len(names)]
    first = {(r["policy"], r["episode"]): r for r in res["rows"]}
    for ep in res["episodes"]:
        cells = []
        for n in names:
            r = first[(n, ep.episode_id)]
            cell = SYMBOL[r["outcome"]]
            if r["product"]:
                cell += f" `{r['product']}`"
            cells.append(cell)
        lines.append(f"| {ep.episode_id} | {ep.split} | {', '.join(ep.tags)} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    result = run()
    print(table(result))
    print()
    print(routes(result))
    print()
    print(grid(result))
    for name, s in result["summary"].items():
        a = s["by_split"]["all"]
        print(
            f"{name}: pass^3 {a['pass_hat_3']:.2f}; wrong buys auto-settled {a['wrong_auto_settled']}, "
            f"shown to a human and approved {a['wrong_human_approved']}"
        )
