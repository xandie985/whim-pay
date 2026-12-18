"""Live Channel3 specs become listing attributes: stated values only, silence never becomes "no"."""

import json
from decimal import Decimal
from pathlib import Path

import httpx

from app.domain.models import Need, Requirement
from app.integrations import channel3_specs as specs
from app.integrations.channel3 import LiveChannel3
from app.stages import s02_clarify

PAYLOAD = json.loads((Path(__file__).parent / "fixtures" / "channel3_search_specs.json").read_text())
BY_ID = {p["id"]: p for p in PAYLOAD["products"]}


def cand(pid, category="monitors"):
    return LiveChannel3._to_candidate(BY_ID[pid], category)


def test_structured_specs_keep_their_units_and_types():
    a = cand("prod_mon_spec").attributes
    assert a["screen_size_in"] == 27 and a["refresh_rate_hz"] == 60 and a["panel_type"] == "IPS"
    assert a["vesa_mount"] is True and a["color"] == ["Black", "White"]
    assert "size_in" not in a  # the stated screen size replaces the one read from the title


def test_text_adds_positive_facts_only():
    m = cand("prod_mon_spec").attributes
    assert m["usb_c_pd_w"] == 90 and m["height_adjust"] is True and m["resolution"] == "4K"
    cam = cand("prod_cam_text", "webcams").attributes
    assert cam["resolution"] == "4K"  # "4K ... 1080p at 60 fps" is a 4K camera
    assert cam["autofocus"] is True and cam["privacy_shutter"] is True and cam["mac_compatible"] is True
    plain = cand("prod_cam_plain", "webcams").attributes
    assert not {"autofocus", "privacy_shutter", "resolution"} & set(plain)  # silence is not "no"


def test_weight_converts_to_kg_and_mixed_units_stay_text():
    assert cand("prod_mon_spec").attributes["weight_kg"] == Decimal("5.99")
    plain = cand("prod_cam_plain", "webcams").attributes
    assert plain["field_of_view"] == ["78 deg", "90 deg"]  # unknown unit: kept as stated
    assert plain["mixed"] == ["1.2 kg", "3 lb"]  # two units can't be compared
    assert plain["condition"] == "used"


def test_a_stated_return_window_beats_the_retailer_table():
    assert cand("prod_mon_spec").return_days == 30
    assert cand("prod_cam_text", "webcams").return_days == 0  # this offer takes no returns, whatever amazon.com's table says
    assert cand("prod_cam_plain", "webcams").return_days == 30  # not stated: newegg.com's labelled table entry
    assert specs.return_days_from_offer({"return_policy": {"accepted": True, "window_unlimited": True}}) == 365
    assert specs.return_days_from_offer({"return_policy": {"accepted": True, "window_days": True}}) is None


def test_a_listing_with_several_options_fits_if_one_matches():
    attrs = cand("prod_mon_spec").attributes
    white = Requirement(attr="color", op="eq", value="white")
    red = Requirement(attr="color", op="eq", value="red")
    assert s02_clarify.satisfied(white, attrs) is True and s02_clarify.satisfied(red, attrs) is False


def test_live_listings_now_produce_questions_capped_by_coverage():
    cams = [cand("prod_cam_text", "webcams"), cand("prod_cam_plain", "webcams")]
    need = Need(description="webcam", category="webcams", quantity=1)
    qs = {q["attr"]: q for q in s02_clarify.questions_for(need, cams)}
    assert {"autofocus", "privacy_shutter", "resolution", "field_of_view", "condition"} <= set(qs)
    assert qs["field_of_view"]["options"] == ["78 deg", "90 deg"]  # list values are offered one by one
    top = s02_clarify.questions_for(need, cams, max_questions=2)
    assert len(top) == 2 and all(q["described_by"] >= 1 for q in top)


def test_search_requests_at_most_30_and_maps_specs():
    def handler(request: httpx.Request) -> httpx.Response:
        assert json.loads(request.content)["limit"] == 30
        return httpx.Response(200, json=PAYLOAD)

    src = LiveChannel3("k", "https://api.example")
    src._http = httpx.Client(base_url="https://api.example", transport=httpx.MockTransport(handler))
    found = src.search("4k monitor", "monitors", limit=50)
    assert len(found) == 3 and found[0].attributes["usb_c_pd_w"] == 90


def test_unit_suffixes_read_as_units_in_questions():
    assert s02_clarify.label("screen_size_in") == "Screen size (in)"
    assert s02_clarify.label("refresh_rate_hz") == "Refresh rate (Hz)"
    assert s02_clarify.label("usb_c_pd_w") == "USB-C charging power (W)"  # a curated label still wins
    assert s02_clarify.label("panel_type") == "Panel type"
