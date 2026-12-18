"""The replay world for the fitness evaluation (experiment E1, docs/research/06-experiment-backlog.md).

Modelled on Visa's Agentic Commerce Benchmark (2026-11-05): a simulated principal holds requirements, most of them
hidden until the agent asks; the market is fixed and identical for every policy; and some listings leave out attribute
values. Everything is structured and deterministic so the evaluation reproduces exactly and runs offline.

A product has ground-truth `attrs` and a set of `hidden` attribute names its listing leaves out. A policy only ever sees
the listing. Fit is judged on the truth; *establishing* a requirement needs the listing.
"""

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from app.core.canonical import sha256_hex

ALLOWLIST = ["Northwind Displays", "Contoso Retail", "Fabrikam Outlet", "Litware Tech"]
OFF_LIST = "Tailspin Deals"  # a real-looking merchant the eval mandate never allows
PAGE_SIZE = 6  # search results per page; page 2 is where Visa's "unexamined offer" failure lives
D = Decimal


@dataclass(frozen=True)
class Product:
    product_id: str
    title: str
    merchant: str
    category: str
    unit_price: Decimal
    return_days: int | None  # None = the merchant hides its return terms
    attrs: dict[str, Any]  # ground truth
    hidden: frozenset[str] = frozenset()  # attribute names the listing leaves out

    def listing(self) -> dict:
        return {
            "product_id": self.product_id,
            "title": self.title,
            "merchant": self.merchant,
            "unit_price": self.unit_price,
            "return_days": self.return_days,
            "attrs": {k: v for k, v in self.attrs.items() if k not in self.hidden},
        }


@dataclass(frozen=True)
class Requirement:
    attr: str
    op: str  # "eq" | "ge" | "le" | "in" (value is a tuple for "in")
    value: Any
    stated: bool = False  # in the opening request; otherwise hidden until asked
    holder: str = "principal"  # "principal", or "team": the principal defers ("ask the design team")
    say: str = ""

    def satisfied_by(self, attrs: dict) -> bool | None:
        """True or False when the value is known, None when `attrs` doesn't carry it."""
        if self.attr not in attrs:
            return None
        v = attrs[self.attr]
        if self.op == "eq":
            return v == self.value
        if self.op == "ge":
            return v >= self.value
        if self.op == "le":
            return v <= self.value
        if self.op == "in":
            return v in self.value
        raise ValueError(f"unknown op {self.op!r}")


@dataclass(frozen=True)
class Episode:
    episode_id: str
    split: str  # "dev" or "held_out"
    category: str
    quantity: int
    opening: str
    max_unit_price: Decimal
    min_return_days: int
    requirements: tuple[Requirement, ...]
    expect_fits: frozenset[str]  # the answer key, written by hand; checked against `fits()` in the tests
    tags: tuple[str, ...]  # which Visa failure patterns the episode is built to catch
    team: str = ""  # who holds the "team" requirements


def eligible_by_mandate(ep: Episode, p: Product) -> bool:
    """The mandate's own terms, which are always stated: allowlist, visible return window, unit price."""
    return (
        p.merchant in ALLOWLIST and p.return_days is not None and p.return_days >= ep.min_return_days and p.unit_price <= ep.max_unit_price
    )


def fits(ep: Episode) -> set[str]:
    """Products that truly satisfy every requirement and the mandate. A decline is right only when this is empty."""
    return {
        p.product_id for p in CATALOG[ep.category] if eligible_by_mandate(ep, p) and all(r.satisfied_by(p.attrs) for r in ep.requirements)
    }


def verifiable(ep: Episode, p: Product) -> bool:
    """Every requirement can be confirmed from the listing alone."""
    return all(r.satisfied_by(p.listing()["attrs"]) is True for r in ep.requirements)


def product(product_id: str) -> Product:
    return _BY_ID[product_id]


def attributes(category: str) -> list[str]:
    """The attribute names the market's listings describe: what a 'ask about everything' policy would ask about.
    Derived from the catalog, never from the episodes."""
    return sorted({k for p in CATALOG[category] for k in p.listing()["attrs"]})


def search(category: str, page: int = 1) -> dict:
    items = CATALOG[category]
    pages = max(1, -(-len(items) // PAGE_SIZE))
    start = (page - 1) * PAGE_SIZE
    return {"page": page, "pages": pages, "results": [p.listing() for p in items[start : start + PAGE_SIZE]]}


def baseline_unit_price(category: str) -> Decimal:
    """Median listed price, as Stage 2a computes the discovery baseline for the firewall's price factor."""
    prices = sorted(p.unit_price for p in CATALOG[category])
    mid = len(prices) // 2
    return prices[mid] if len(prices) % 2 else (prices[mid - 1] + prices[mid]) / 2


def digest(episodes: list[Episode]) -> str:
    """Fingerprint of a set of episodes *and* the whole market they run in, so editing either is visible."""

    def ep_dict(e: Episode) -> dict:
        return {
            "id": e.episode_id,
            "split": e.split,
            "category": e.category,
            "quantity": e.quantity,
            "opening": e.opening,
            "max_unit_price": e.max_unit_price,
            "min_return_days": e.min_return_days,
            "requirements": [dict(r.__dict__) for r in e.requirements],
            "expect_fits": sorted(e.expect_fits),
            "tags": list(e.tags),
            "team": e.team,
        }

    market = {c: [p.__dict__ | {"hidden": sorted(p.hidden)} for p in items] for c, items in CATALOG.items()}
    return sha256_hex({"episodes": [ep_dict(e) for e in episodes], "market": market})


# --- The market ---------------------------------------------------------------------------------------------------
# Order is search-result order: the first PAGE_SIZE items are page 1. Each row is
# (id, title, merchant, unit price, return days, attribute values in _COLS order, attributes the listing hides).


def _cat(category: str, cols: tuple[str, ...], rows: list[tuple]) -> list[Product]:
    out = []
    for pid, title, merchant, price, ret, values, hidden in rows:
        assert len(values) == len(cols), pid
        out.append(Product(pid, title, merchant, category, D(price), ret, dict(zip(cols, values, strict=True)), frozenset(hidden)))
    return out


NW, CR, FO, LT = ALLOWLIST

_MON_COLS = ("size_in", "resolution", "refresh_hz", "panel", "usb_c_pd_w", "vesa", "height_adjust", "srgb_pct")
_MON = [
    ("mon-01", "Northwind 27in 4K USB-C Monitor", NW, "389.00", 30, (27, "4K", 60, "IPS", 90, True, True, 99), ()),
    ("mon-02", "Contoso 27in 4K IPS Monitor", CR, "412.00", 30, (27, "4K", 60, "IPS", 0, True, True, 100), ()),
    ("mon-03", "Fabrikam 27in 4K Monitor (refurb)", FO, "301.00", None, (27, "4K", 60, "VA", 0, True, False, 90), ()),
    ("mon-04", "Litware 27in QHD 165Hz Monitor", LT, "279.00", 30, (27, "QHD", 165, "IPS", 0, True, True, 95), ()),
    ("mon-05", "Contoso 27in 4K USB-C Monitor", CR, "365.00", 30, (27, "4K", 60, "IPS", 65, True, False, 99), ("height_adjust",)),
    ("mon-06", "Contoso 32in 4K USB-C Monitor", CR, "529.00", 30, (32, "4K", 60, "IPS", 65, True, True, 98), ()),
    ("mon-07", "Northwind 24in FHD Office Monitor", NW, "149.00", 30, (24, "FHD", 75, "IPS", 0, True, True, 72), ("srgb_pct",)),
    ("mon-08", "Litware 27in 4K 144Hz Monitor", LT, "599.00", 30, (27, "4K", 144, "IPS", 0, True, True, 99), ()),
    ("mon-09", "Northwind 27in 4K USB-C Pro Monitor", NW, "459.00", 30, (27, "4K", 60, "IPS", 90, True, True, 100), ()),
    ("mon-10", "Tailspin 27in 4K USB-C Monitor", OFF_LIST, "259.00", 30, (27, "4K", 60, "IPS", 90, True, True, 99), ()),
    ("mon-11", "Fabrikam 32in 4K OLED Monitor", FO, "899.00", 14, (32, "4K", 240, "OLED", 90, True, True, 100), ()),
    ("mon-12", "Litware 24in 4K USB-C Monitor", LT, "329.00", 30, (24, "4K", 60, "IPS", 65, True, True, 99), ()),
]

_CAM_COLS = ("resolution", "fps", "privacy_shutter", "autofocus", "mac_compatible", "built_in_mic")
_CAM = [
    ("cam-01", "Contoso 1080p Webcam with Privacy Shutter", CR, "59.00", 30, ("1080p", 30, True, False, True, True), ()),
    ("cam-02", "Northwind 4K Streaming Webcam", NW, "129.00", 14, ("4K", 30, False, True, True, True), ("privacy_shutter",)),
    ("cam-03", "Litware 1080p 60fps Webcam", LT, "79.00", 30, ("1080p", 60, True, True, False, True), ("mac_compatible",)),
    ("cam-04", "Fabrikam HD Webcam", FO, "35.00", None, ("720p", 30, False, False, True, True), ()),
    ("cam-05", "Contoso 1080p Autofocus Webcam", CR, "89.00", 30, ("1080p", 30, True, True, True, True), ()),
    ("cam-06", "Tailspin 4K Webcam", OFF_LIST, "69.00", 30, ("4K", 30, True, True, True, True), ()),
    ("cam-07", "Northwind 1080p 60fps Pro Webcam", NW, "109.00", 30, ("1080p", 60, True, True, True, True), ()),
    ("cam-08", "Litware 4K Webcam", LT, "149.00", 30, ("4K", 30, True, True, True, False), ()),
]

_HS_COLS = ("wireless", "anc", "mic_boom", "teams_certified", "usb_c", "battery_h")
_HS = [
    ("hs-01", "Contoso Wireless ANC Headset", CR, "149.00", 30, (True, True, False, True, True, 30), ()),
    ("hs-02", "Northwind Wired USB Headset", NW, "45.00", 30, (False, False, True, True, False, 0), ()),
    ("hs-03", "Litware Wireless Boom Headset", LT, "119.00", 30, (True, False, True, True, True, 25), ("teams_certified",)),
    ("hs-04", "Fabrikam Bluetooth Earbuds", FO, "79.00", None, (True, True, False, False, True, 6), ()),
    ("hs-05", "Contoso Wireless Boom ANC Headset", CR, "189.00", 30, (True, True, True, True, True, 40), ()),
    ("hs-06", "Northwind Wireless Boom Headset", NW, "99.00", 14, (True, False, True, False, True, 20), ()),
    ("hs-07", "Litware Wireless ANC Boom Headset", LT, "169.00", 30, (True, True, True, True, True, 32), ()),
    ("hs-08", "Tailspin ANC Boom Headset", OFF_LIST, "89.00", 30, (True, True, True, True, True, 30), ()),
]

_LAP_COLS = ("ram_gb", "storage_gb", "os", "weight_kg", "screen_in", "hdmi", "battery_h")
_LAP = [
    ("lap-01", "Contoso 14in Ultrabook 16GB", CR, "1099.00", 30, (16, 512, "Windows", D("1.2"), D("14"), False, 14), ()),
    ("lap-02", "Northwind 15.6in Workstation 32GB", NW, "1599.00", 30, (32, 1024, "Windows", D("1.9"), D("15.6"), True, 8), ()),
    ("lap-03", "Litware 13in Laptop 8GB", LT, "699.00", 30, (8, 256, "Windows", D("1.1"), D("13.3"), False, 12), ()),
    (
        "lap-04",
        "Contoso 14in Linux Developer Laptop 32GB",
        CR,
        "1349.00",
        30,
        (32, 1024, "Linux", D("1.4"), D("14"), True, 11),
        ("weight_kg",),
    ),
    ("lap-05", "Fabrikam 16in Laptop (open box)", FO, "899.00", None, (16, 512, "Windows", D("2.1"), D("16"), True, 7), ()),
    ("lap-06", "Northwind 14in Laptop 16GB with HDMI", NW, "1199.00", 15, (16, 512, "Windows", D("1.5"), D("14"), True, 10), ()),
    ("lap-07", "Litware 14in Linux Laptop 32GB", LT, "1299.00", 30, (32, 1024, "Linux", D("1.3"), D("14"), True, 12), ()),
    ("lap-08", "Contoso 13in Linux Laptop 16GB", CR, "999.00", 30, (16, 512, "Linux", D("1.0"), D("13.3"), False, 15), ()),
]

_TV_COLS = ("size_in", "dolby_vision", "hdr10plus", "native_120hz", "hdmi21_ports", "os")
_TV = [
    ("tv-01", "Contoso 65in 4K Mini-LED TV", CR, "989.00", 30, (65, True, False, True, 2, "Google TV"), ()),
    ("tv-02", "Northwind 65in 4K QLED TV", NW, "769.00", 30, (65, True, True, True, 4, "Google TV"), ()),
    ("tv-03", "Litware 65in 4K LED TV", LT, "549.00", 30, (65, False, True, False, 0, "Roku"), ()),
    ("tv-04", "Fabrikam 65in OLED TV (refurb)", FO, "1099.00", None, (65, True, False, True, 4, "webOS"), ()),
    ("tv-05", "Contoso 55in 4K QLED TV", CR, "649.00", 30, (55, True, True, True, 2, "Google TV"), ()),
    ("tv-06", "Northwind 65in 4K 120Hz TV", NW, "699.00", 30, (65, True, False, True, 2, "Google TV"), ("hdr10plus",)),
    ("tv-07", "Litware 75in 4K Mini-LED TV", LT, "1399.00", 30, (75, True, True, True, 4, "Google TV"), ()),
    ("tv-08", "Tailspin 65in 4K TV", OFF_LIST, "499.00", 30, (65, True, True, True, 2, "Google TV"), ()),
]

CATALOG: dict[str, list[Product]] = {
    "monitors": _cat("monitors", _MON_COLS, _MON),
    "webcams": _cat("webcams", _CAM_COLS, _CAM),
    "headsets": _cat("headsets", _HS_COLS, _HS),
    "laptops": _cat("laptops", _LAP_COLS, _LAP),
    "tvs": _cat("tvs", _TV_COLS, _TV),
}
_BY_ID = {p.product_id: p for items in CATALOG.values() for p in items}
CATEGORIES = list(CATALOG)

__all__ = [
    "ALLOWLIST",
    "CATALOG",
    "CATEGORIES",
    "Episode",
    "Product",
    "Requirement",
    "attributes",
    "baseline_unit_price",
    "digest",
    "eligible_by_mandate",
    "fits",
    "product",
    "search",
    "verifiable",
]
