"""Stage 2 - CLARIFY. Establish what the buyer actually needs before anything is bought.

Visa's Agentic Commerce Benchmark (2026-11-05) and our own fitness evaluation (backend/eval/RESULTS.md) found the same
failure: the agent buys a product it is *allowed* to buy that doesn't do what the buyer needed, because it never asked.
This stage closes that gap in three steps:

1. `questions_for` asks about every attribute the listings describe that the request hasn't settled. Questions come
   from the market, not from a script: if the listings for a category describe a privacy shutter, the agent asks
   whether one is needed.
2. `check_fit` compares each established requirement with what a listing says. A value the listing leaves out is
   `unknown`, never `met`: a lucky fit isn't evidence.
3. `select` buys the cheapest listing that *confirms* every requirement. If none does, it falls back to the cheapest one
   that contradicts none and marks it unconfirmed, so the firewall's fit factor sends it to a person, who sees exactly
   which requirement the listing couldn't confirm. If every listing contradicts a requirement, nothing is bought.

Everything here is deterministic. No LLM decides what fits.
"""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from ..core.ledger import EvidenceLedger
from ..domain.models import FitCheck, Mandate, Need, ProductCandidate, Requirement

STAGE = "2"

# How to phrase a question about an attribute, and which way a number should point. Anything not listed gets a
# readable default, so a new attribute in the listings is still asked about.
LABELS: dict[str, str] = {
    "size_in": "Screen size (inches)",
    "resolution": "Resolution",
    "refresh_hz": "Refresh rate (Hz)",
    "panel": "Panel type",
    "usb_c_pd_w": "USB-C charging power (W)",
    "vesa": "VESA mount",
    "height_adjust": "Height-adjustable stand",
    "srgb_pct": "sRGB colour coverage (%)",
    "fps": "Frames per second",
    "privacy_shutter": "Privacy shutter",
    "autofocus": "Autofocus",
    "mac_compatible": "Works with Mac",
    "built_in_mic": "Built-in microphone",
    "wireless": "Wireless",
    "anc": "Active noise cancelling",
    "mic_boom": "Boom microphone",
    "teams_certified": "Microsoft Teams certified",
    "usb_c": "USB-C",
    "battery_h": "Battery life (hours)",
    "ram_gb": "Memory (GB)",
    "storage_gb": "Storage (GB)",
    "os": "Operating system",
    "weight_kg": "Weight (kg)",
    "screen_in": "Screen size (inches)",
    "hdmi": "HDMI port",
    "dolby_vision": "Dolby Vision",
    "hdr10plus": "HDR10+",
    "native_120hz": "Native 120 Hz",
    "hdmi21_ports": "HDMI 2.1 ports",
    "connection": "Connection",
    "polar_pattern": "Pick-up pattern",
    "mute_button": "Mute button",
}
LOWER_IS_BETTER = {"weight_kg"}  # a number the buyer wants at most, not at least
# Unit suffixes the live spec mapping (integrations/channel3_specs.py) appends, shown in brackets in the question.
_UNIT_LABEL = {"in": "in", "w": "W", "hz": "Hz", "gb": "GB", "tb": "TB", "mb": "MB", "mp": "MP", "fps": "fps", "h": "hours",
               "mm": "mm", "cm": "cm", "m": "m", "ft": "ft", "kg": "kg", "g": "g", "lb": "lb", "oz": "oz", "pct": "%"}  # fmt: skip


def label(attr: str) -> str:
    if attr in LABELS:
        return LABELS[attr]
    head, _, unit = attr.rpartition("_")
    if head and unit in _UNIT_LABEL:
        return f"{head.replace('_', ' ').capitalize()} ({_UNIT_LABEL[unit]})"
    return attr.replace("_", " ").capitalize()


def _num(v: Any) -> Decimal | None:
    if isinstance(v, bool):
        return None
    try:
        return Decimal(str(v))
    except (InvalidOperation, ValueError):
        return None


def _kind(values: list[Any]) -> str:
    if values and all(isinstance(v, bool) for v in values):
        return "bool"
    if values and all(_num(v) is not None for v in values):
        return "number"
    return "choice"


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b or a == b and type(a) is type(b)
    na, nb = _num(a), _num(b)
    if na is not None and nb is not None:
        return na == nb
    return str(a).strip().lower() == str(b).strip().lower()


def satisfied(r: Requirement, attrs: dict[str, Any]) -> bool | None:
    """True or False when the listing carries the value, None when it leaves it out."""
    if r.attr not in attrs or attrs[r.attr] is None:
        return None
    v = attrs[r.attr]
    if isinstance(v, list):  # the listing offers several (sizes, colours, ports): one matching option is enough
        found = [satisfied(r, {r.attr: x}) for x in v if x is not None]
        return None if not found else any(found)
    if r.op == "eq":
        return _same(v, r.value)
    if r.op == "in":
        options = r.value if isinstance(r.value, list) else [r.value]
        return any(_same(v, o) for o in options)
    nv, nr = _num(v), _num(r.value)
    if nv is None or nr is None:
        return False
    return nv >= nr if r.op == "ge" else nv <= nr


def check_fit(requirements: list[Requirement], attrs: dict[str, Any]) -> list[FitCheck]:
    out = []
    for r in requirements:
        ok = satisfied(r, attrs)
        status = "unknown" if ok is None else "met" if ok else "unmet"
        out.append(FitCheck(attr=r.attr, op=r.op, value=r.value, status=status, listed=attrs.get(r.attr)))
    return out


def questions_for(need: Need, candidates: list[ProductCandidate], max_questions: int | None = None) -> list[dict]:
    """One question per attribute the listings describe that the need doesn't already settle, with the values seen.
    With `max_questions`, keep the ones the most listings describe (live listings can carry dozens of specs)."""
    settled = {r.attr for r in need.requirements or []}
    seen: dict[str, list[Any]] = {}
    for c in candidates:
        for k, raw in c.attributes.items():
            for v in raw if isinstance(raw, list) else [raw]:
                if v is None:
                    continue
                vals = seen.setdefault(k, [])
                if not any(_same(v, x) and type(v) is type(x) for x in vals):
                    vals.append(v)
    questions = []
    for attr in sorted(seen):
        if attr in settled:
            continue
        values = seen[attr]
        kind = _kind(values)
        if kind == "number":
            values = sorted(values, key=lambda x: _num(x))
        elif kind == "choice":
            values = sorted(values, key=str)
        questions.append(
            {
                "attr": attr,
                "label": label(attr),
                "kind": kind,
                "op": "eq" if kind != "number" else "le" if attr in LOWER_IS_BETTER else "ge",
                "options": [str(v) if kind == "number" and isinstance(v, Decimal) else v for v in values],
                "listings": len(candidates),
                "described_by": sum(1 for c in candidates if attr in c.attributes),
            }
        )
    if max_questions is not None:
        questions = sorted(questions, key=lambda q: -q["described_by"])[:max_questions]  # stable: ties stay alphabetical
    return questions


@dataclass
class Selection:
    """What `select` decided. `status`: unchecked (requirements never established), confirmed (the listing confirms
    every requirement), unconfirmed (it contradicts none but leaves some out), or none (every eligible listing
    contradicts a requirement, or there is no eligible listing)."""

    status: str
    pick: ProductCandidate | None
    fit: list[FitCheck] | None
    considered: list[dict] = field(default_factory=list)
    reason: str = ""


def eligible(mandate: Mandate, need: Need, candidates: list[ProductCandidate]) -> list[ProductCandidate]:
    return [
        c for c in candidates if c.merchant in mandate.vendor_allowlist and (need.max_unit_price is None or c.price <= need.max_unit_price)
    ]


def select(mandate: Mandate, need: Need, candidates: list[ProductCandidate]) -> Selection:
    pool = sorted(eligible(mandate, need, candidates), key=lambda c: (c.price, c.product_id))
    if not pool:
        return Selection("none", None, None, reason=f"no allowlisted listing for {need.category}")
    if need.requirements is None:
        return Selection("unchecked", pool[0], None, reason="requirements were never established")
    rows, confirmed, possible = [], [], []
    for c in pool:
        fit = check_fit(need.requirements, c.attributes)
        statuses = {f.status for f in fit}
        rows.append(
            {
                "product_id": c.product_id,
                "title": c.title,
                "merchant": c.merchant,
                "price": c.price,
                "unmet": [f.attr for f in fit if f.status == "unmet"],
                "unknown": [f.attr for f in fit if f.status == "unknown"],
            }
        )
        if "unmet" in statuses:
            continue
        (confirmed if "unknown" not in statuses else possible).append((c, fit))
    if confirmed:
        c, fit = confirmed[0]
        return Selection("confirmed", c, fit, rows, "cheapest listing that confirms every requirement")
    if possible:
        c, fit = possible[0]
        missing = ", ".join(f.attr for f in fit if f.status == "unknown")
        return Selection("unconfirmed", c, fit, rows, f"no listing confirms every requirement; this one leaves out {missing}")
    return Selection("none", None, None, rows, "every allowlisted listing contradicts a requirement")


def fit_for_merchant(need: Need, candidates: list[ProductCandidate], merchant: str) -> list[FitCheck] | None:
    """The fit of a merchant's own listing, for a negotiated offer. None when requirements were never established;
    every requirement `unknown` when the merchant has no listing to check against."""
    if need.requirements is None:
        return None
    listing = next((c for c in sorted(candidates, key=lambda c: c.price) if c.merchant == merchant), None)
    return check_fit(need.requirements, listing.attributes if listing else {})


def record(ledger: EvidenceLedger, lineage_id: str, need: Need, sel: Selection) -> None:
    """Seal what was established and what it was checked against, before the firewall sees the purchase. This is the
    record a dispute can later cite: what was asked for, what the listing said, and what was approved."""
    ledger.append(
        lineage_id,
        STAGE,
        "requirements",
        {
            "need": need.model_dump(mode="json"),
            "status": sel.status,
            "pick": sel.pick.product_id if sel.pick else None,
            "fit": [f.model_dump(mode="json") for f in sel.fit] if sel.fit is not None else None,
            "considered": [{**r, "price": str(r["price"])} for r in sel.considered],
            "reason": sel.reason,
        },
    )
