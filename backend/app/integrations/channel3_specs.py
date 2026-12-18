"""What a live Channel3 listing says about a product, as `ProductCandidate.attributes` for Stage 2 clarify.

Channel3's Product (POST /v1/search and GET /v1/products/{id} share the schema) carries specs in three places:

- `structured_attributes`: {handle: [values]}, e.g. {"screen_size": ["27 in"], "color": ["black", "white"]}.
- the offer's `dimensions.weight`: {number, unit}.
- `title` and `key_features`: free text.

The rules, the same as for the replay catalogue: a value goes in only when the listing states it. Free text can only ever
add a *positive* fact ("autofocus" in a feature list means it has autofocus). Silence never becomes `False`: a listing
that doesn't mention a privacy shutter may still have one, and the fit check must say "listing doesn't say", not "no".

The offer's `return_policy` is mapped too (`return_days_from_offer`), since a stated window beats the labelled
per-retailer table.
"""

import re
from decimal import Decimal, InvalidOperation
from typing import Any

MAX_ATTRIBUTES = 24  # a listing with dozens of handles shouldn't flood the questions

# Units Channel3 or merchants write after a number, mapped to the suffix the attribute name gets, so the question can
# say what the number means ("Screen size (in)") and two listings in different units never compare as equal.
UNITS = {
    "in": "in", "inch": "in", "inches": "in", '"': "in", "″": "in",
    "w": "w", "watt": "w", "watts": "w",
    "hz": "hz",
    "gb": "gb", "tb": "tb", "mb": "mb",
    "mp": "mp", "fps": "fps",
    "h": "h", "hr": "h", "hrs": "h", "hours": "h",
    "mm": "mm", "cm": "cm", "m": "m", "ft": "ft",
    "kg": "kg", "g": "g", "lb": "lb", "lbs": "lb", "oz": "oz",
    "%": "pct",
}  # fmt: skip
_NUM_UNIT = re.compile(r"^\s*(-?\d+(?:[.,]\d+)?)\s*([a-z%\"″]*)\s*$", re.I)
_YES = {"yes", "true", "y", "included", "supported"}
_NO = {"no", "false", "n", "not included", "not supported", "none"}

_TO_KG = {"mg": Decimal("0.000001"), "g": Decimal("0.001"), "kg": Decimal(1), "oz": Decimal("0.0283495"), "lb": Decimal("0.453592")}


def _handle(h: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", h.strip().lower()).strip("_")


def _scalar(raw: str) -> tuple[Any, str | None]:
    """'27 in' -> (27, 'in'); 'Yes' -> (True, None); 'IPS' -> ('IPS', None)."""
    s = str(raw).strip()
    low = s.lower()
    if low in _YES:
        return True, None
    if low in _NO:
        return False, None
    m = _NUM_UNIT.match(s)
    if m and (m.group(2) == "" or m.group(2).lower() in UNITS):
        try:
            n = Decimal(m.group(1).replace(",", "."))
        except InvalidOperation:
            return s, None
        n = int(n) if n == n.to_integral_value() else n
        return n, UNITS.get(m.group(2).lower()) if m.group(2) else None
    return s, None


def from_structured(structured: dict[str, list[str]] | None) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for raw_handle, raw_values in (structured or {}).items():
        handle = _handle(raw_handle)
        values = [v for v in (raw_values or []) if str(v).strip()]
        if not handle or not values:
            continue
        parsed = [_scalar(v) for v in values]
        units = {u for _, u in parsed}
        if len(units) > 1:  # mixed units can't be compared: keep the text as stated
            parsed = [(str(v).strip(), None) for v in values]
            units = {None}
        (unit,) = units
        key = handle if unit is None or handle.endswith(f"_{unit}") else f"{handle}_{unit}"
        vals = [v for v, _ in parsed]
        out[key] = vals[0] if len(vals) == 1 else vals
        if len(out) >= MAX_ATTRIBUTES:
            break
    return out


def weight_kg(offer: dict) -> Decimal | None:
    w = ((offer or {}).get("dimensions") or {}).get("weight") or {}
    factor = _TO_KG.get(str(w.get("unit", "")).lower())
    try:
        n = Decimal(str(w.get("number")))
    except (InvalidOperation, TypeError):
        return None
    if factor is None or not n.is_finite() or n <= 0:
        return None
    return (n * factor).quantize(Decimal("0.01"))


_RES = [("4K", r"\b(4k|2160p|uhd)\b"), ("1440p", r"\b(1440p|qhd|2k)\b"), ("1080p", r"\b(1080p|full hd|fhd)\b"), ("720p", r"\b720p\b")]
_FLAGS = {
    "autofocus": r"\bauto[- ]?focus\b",
    "privacy_shutter": r"\bprivacy (shutter|cover)\b",
    "height_adjust": r"\bheight[- ]adjust",
    "anc": r"\b(active noise cancell?ing|anc)\b",
    "wireless": r"\bwireless\b",
    "teams_certified": r"\bteams[- ]certified\b|\bcertified for (microsoft )?teams\b",
    "mac_compatible": r"\b(macos|mac os|works with mac|compatible with mac)\b",
}
_PD_W = re.compile(r"(\d{2,3})\s?w\b", re.I)
_SIZE_IN = re.compile(r"(\d{2}(?:\.\d)?)\s?(?:\"|″|-inch|\s?inch|in\b)", re.I)


def from_text(title: str, features: list[str] | None) -> dict[str, Any]:
    """Positive facts only, from the title and the feature bullets. Absence adds nothing."""
    lines = [title or "", *(f for f in features or [] if isinstance(f, str))]
    text = " \n ".join(lines).lower()
    out: dict[str, Any] = {}
    for label, pattern in _RES:  # highest first: "4K with 1080p at 60 fps" is a 4K camera
        if re.search(pattern, text):
            out["resolution"] = label
            break
    for attr, pattern in _FLAGS.items():
        if re.search(pattern, text):
            out[attr] = True
    for line in lines:
        low = line.lower()
        if ("usb-c" in low or "usb c" in low or "power delivery" in low) and (m := _PD_W.search(line)):
            out["usb_c_pd_w"] = int(m.group(1))
            break
    if m := _SIZE_IN.search(title or ""):
        n = Decimal(m.group(1))
        out["size_in"] = int(n) if n == n.to_integral_value() else n
    return out


def attributes(product: dict, offer: dict) -> dict[str, Any]:
    """Everything the listing states. Structured specs win over text when both give the same attribute."""
    attrs = from_text(product.get("title", ""), product.get("key_features"))
    structured = from_structured(product.get("structured_attributes"))
    if any(k.endswith("_in") and ("size" in k or "screen" in k) for k in structured):
        attrs.pop("size_in", None)  # the stated screen size replaces the one read from the title
    attrs.update(structured)
    if (kg := weight_kg(offer)) is not None:
        attrs["weight_kg"] = kg
    if offer.get("condition"):
        attrs["condition"] = offer["condition"]
    return attrs


def return_days_from_offer(offer: dict) -> int | None:
    """The offer's own return window, when it states one. None = not stated, so the caller falls back."""
    rp = (offer or {}).get("return_policy")
    if not isinstance(rp, dict):
        return None
    if rp.get("accepted") is False:
        return 0
    if rp.get("window_unlimited"):
        return 365
    days = rp.get("window_days")
    return days if isinstance(days, int) and not isinstance(days, bool) and days >= 0 else None
