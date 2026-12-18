"""Ask before buying (Stage 2, clarify): questions come from the listings, a missing value is never a fit, the
firewall's fit factor escalates anything unconfirmed, and a need nothing fits is declined rather than bought."""

from decimal import Decimal

from fastapi.testclient import TestClient

from app.core.ledger import EvidenceLedger
from app.domain.models import Need, ProductCandidate, Proposal, Requirement
from app.main import app
from app.orchestrator import DEMO_MANDATE
from app.stages import s02_clarify, s03_govern

client = TestClient(app)

WEBCAM = {"description": "1080p webcam newegg", "category": "webcams", "quantity": 2, "method": "direct"}
MONITOR = {"description": "27in 4K monitor", "category": "monitors", "quantity": 3, "method": "negotiate"}


def cand(pid, merchant, price, **attrs):
    return ProductCandidate(product_id=pid, title=pid, merchant=merchant, category="webcams", price=Decimal(price), attributes=attrs)


def req(attr, value, op="eq"):
    return Requirement(attr=attr, op=op, value=value)


# --- unit -----------------------------------------------------------------------------------------------------------


def test_questions_come_from_the_listings_and_skip_settled_attributes():
    cands = [cand("a", "Contoso Retail", "59", privacy_shutter=True, fps=30), cand("b", "Contoso Retail", "89", fps=60, os="macOS")]
    need = Need(description="webcam", category="webcams", quantity=1, requirements=[req("os", "macOS")])
    qs = {q["attr"]: q for q in s02_clarify.questions_for(need, cands)}
    assert set(qs) == {"privacy_shutter", "fps"}
    assert qs["privacy_shutter"]["kind"] == "bool"
    assert qs["fps"]["kind"] == "number" and qs["fps"]["op"] == "ge" and qs["fps"]["options"] == [30, 60]
    assert qs["privacy_shutter"]["described_by"] == 1


def test_weight_is_asked_as_a_maximum():
    need = Need(description="laptop", category="laptops", quantity=1)
    (q,) = s02_clarify.questions_for(need, [cand("a", "x", "1", weight_kg=Decimal("1.2"))])
    assert q["op"] == "le"


def test_a_value_the_listing_leaves_out_is_unknown_never_met():
    fit = s02_clarify.check_fit([req("privacy_shutter", True), req("fps", 60, "ge"), req("os", "linux")], {"fps": 30, "os": "Linux"})
    assert [f.status for f in fit] == ["unknown", "unmet", "met"]


def test_numbers_compare_across_types():
    assert s02_clarify.satisfied(req("weight_kg", 1.4, "le"), {"weight_kg": Decimal("1.3")}) is True
    assert s02_clarify.satisfied(req("ram_gb", 32, "ge"), {"ram_gb": 16}) is False
    assert s02_clarify.satisfied(req("hdmi", True), {"hdmi": 1}) is False  # a bool requirement wants a bool


def test_select_prefers_a_confirmed_fit_over_a_cheaper_silent_one():
    cands = [cand("cheap", "Contoso Retail", "50"), cand("ok", "Contoso Retail", "80", privacy_shutter=True)]
    need = Need(description="w", category="webcams", quantity=1, requirements=[req("privacy_shutter", True)])
    sel = s02_clarify.select(DEMO_MANDATE, need, cands)
    assert sel.status == "confirmed" and sel.pick.product_id == "ok"


def test_select_falls_back_to_an_unconfirmed_listing_and_declines_on_contradiction():
    need = Need(description="w", category="webcams", quantity=1, requirements=[req("privacy_shutter", True)])
    silent, no = cand("silent", "Contoso Retail", "50"), cand("no", "Contoso Retail", "40", privacy_shutter=False)
    sel = s02_clarify.select(DEMO_MANDATE, need, [silent, no])
    assert sel.status == "unconfirmed" and sel.pick.product_id == "silent"
    sel = s02_clarify.select(DEMO_MANDATE, need, [cand("no", "Contoso Retail", "40", privacy_shutter=False)])
    assert sel.status == "none" and sel.pick is None


def test_select_ignores_listings_off_the_allowlist_even_when_they_fit():
    need = Need(description="w", category="webcams", quantity=1, requirements=[req("privacy_shutter", True)])
    sel = s02_clarify.select(DEMO_MANDATE, need, [cand("t", "Tailspin Deals", "10", privacy_shutter=True)])
    assert sel.status == "none"


def _proposal(fit):
    return Proposal(
        lineage_id="FIT.TEST",
        origin="discovery",
        vendor="Contoso Retail",
        category="webcams",
        sku="x",
        unit_price=Decimal("59"),
        quantity=1,
        return_days=30,
        baseline_unit_price=Decimal("94"),
        fit=fit,
    )


def test_fit_factor_is_absent_when_requirements_were_never_established():
    d = s03_govern.evaluate(EvidenceLedger(":memory:"), DEMO_MANDATE, _proposal(None), Decimal("0"))
    assert [f.name for f in d.factors] == ["warrant", "reversibility", "price", "budget"] and d.route == "AUTO_SETTLE"


def test_an_unconfirmed_fit_goes_to_a_person_even_under_the_auto_threshold():
    fit = s02_clarify.check_fit([req("privacy_shutter", True)], {})
    d = s03_govern.evaluate(EvidenceLedger(":memory:"), DEMO_MANDATE, _proposal(fit), Decimal("0"))
    assert d.route == "HUMAN_APPROVAL"
    f = next(f for f in d.factors if f.name == "fit")
    assert not f.passed and not f.hard and "privacy_shutter" in f.detail


def test_a_confirmed_fit_still_auto_settles():
    fit = s02_clarify.check_fit([req("privacy_shutter", True)], {"privacy_shutter": True})
    d = s03_govern.evaluate(EvidenceLedger(":memory:"), DEMO_MANDATE, _proposal(fit), Decimal("0"))
    assert d.route == "AUTO_SETTLE" and next(f for f in d.factors if f.name == "fit").passed


# --- API and run ----------------------------------------------------------------------------------------------------


def test_clarify_endpoint_returns_questions_per_need():
    body = client.post("/api/clarify", json={"needs": [WEBCAM, MONITOR]}).json()
    cam, mon = body["needs"]
    assert {q["attr"] for q in cam["questions"]} == {"autofocus", "mac_compatible", "privacy_shutter", "resolution"}
    assert any(q["attr"] == "usb_c_pd_w" and q["kind"] == "number" for q in mon["questions"])


def _start(*needs):
    return client.post("/api/runs", json={"needs": list(needs)}).json()


def _ledger_kinds(snap):
    return [e["kind"] for e in client.get(f"/api/runs/{snap['run_id']}/ledger").json()["entries"]]


def test_no_requirements_beyond_the_request_keeps_the_old_route():
    snap = _start({**WEBCAM, "requirements": []})
    (item,) = snap["items"]
    assert item["status"] == "settled" and item["fit_status"] == "confirmed"
    assert {f["name"]: f["passed"] for f in item["decision"]["factors"]}["fit"] is True


def test_an_answer_changes_what_is_bought_and_is_sealed():
    snap = _start({**WEBCAM, "requirements": [{"attr": "autofocus", "value": True}]})
    (item,) = snap["items"]
    assert item["offer"]["sku"] == "c3-cam-2"  # the cheaper 1080p webcam has no autofocus
    assert item["fit_status"] == "confirmed"
    assert "requirements" in _ledger_kinds(snap)


def test_a_requirement_the_listing_is_silent_on_waits_for_a_person():
    snap = _start({**WEBCAM, "requirements": [{"attr": "autofocus", "value": True}, {"attr": "privacy_shutter", "value": True}]})
    (item,) = snap["items"]
    assert item["status"] == "awaiting_approval" and item["fit_status"] == "unconfirmed"
    assert any("privacy_shutter" in r for r in item["decision"]["reasons"])


def test_a_need_nothing_fits_is_declined_not_bought():
    snap = _start({**WEBCAM, "requirements": [{"attr": "resolution", "value": "8K"}]})
    assert snap["items"] == [] and snap["complete"] is True
    assert snap["declined"][0]["category"] == "webcams"
    assert "no_fit" in _ledger_kinds(snap)


def test_negotiation_excludes_sellers_whose_listing_contradicts_a_requirement():
    snap = _start({**MONITOR, "requirements": [{"attr": "usb_c_pd_w", "op": "ge", "value": 60}]})
    (item,) = snap["items"]
    assert item["offer"]["seller_id"] == "Northwind Displays" and item["fit_status"] == "confirmed"
    events = client.get(f"/api/runs/{snap['run_id']}/events?follow=false").text
    assert "sellers_excluded_on_fit" in events and "Contoso Retail" in events
