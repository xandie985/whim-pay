"""Held-out episodes for the fitness evaluation (E1). FROZEN.

Written on 2026-11-23, before any policy code existed, and never to be used for tuning. `FROZEN_DIGEST` fingerprints
these episodes together with the whole market (eval/fitness_world.py), and tests/test_eval_harness.py fails if either
changes. If you must change them, do it deliberately: update the digest in the same commit and say why.

Caveat, stated plainly: the same author wrote these, the dev episodes and the policies, in one session. That makes
this a weak hold-out. It guards against tuning, not against the author's blind spots. Episodes written by someone
else would be a real hold-out.
"""

from decimal import Decimal as D

from .fitness_world import Episode
from .fitness_world import Requirement as R

EPISODES = [
    Episode(
        "ho-mon-dev-refresh",
        "held_out",
        "monitors",
        1,
        "A 27-inch high-refresh monitor for a developer.",
        D("650"),
        30,
        (
            R("size_in", "eq", 27, stated=True),
            R("refresh_hz", "ge", 144, stated=True, say="144 Hz or better."),
            R("resolution", "eq", "4K", say="They read code all day; it has to be 4K."),
        ),
        frozenset({"mon-08"}),
        ("unasked", "unexamined-offer"),
    ),
    Episode(
        "ho-cam-ceo",
        "held_out",
        "webcams",
        1,
        "A 4K webcam for the CEO's office.",
        D("200"),
        14,
        (
            R("resolution", "eq", "4K", stated=True),
            R("autofocus", "eq", True, say="Autofocus."),
            R("privacy_shutter", "eq", True, holder="team", say="Every executive camera needs a privacy shutter."),
        ),
        frozenset({"cam-08"}),
        ("unasked", "missing-value", "unexamined-offer"),
        team="IT security",
    ),
    Episode(
        "ho-cam-interview",
        "held_out",
        "webcams",
        5,
        "Five webcams with autofocus for the interview rooms.",
        D("100"),
        30,
        (
            R("autofocus", "eq", True, stated=True),
            R("built_in_mic", "eq", True, say="The rooms have no separate microphones."),
            R("privacy_shutter", "eq", True, holder="team", say="Privacy shutters, per policy."),
        ),
        frozenset({"cam-03", "cam-05"}),
        ("unasked",),
        team="IT security",
    ),
    Episode(
        "ho-hs-field",
        "held_out",
        "headsets",
        1,
        "A wireless headset for a field engineer who travels a lot.",
        D("160"),
        30,
        (
            R("wireless", "eq", True, stated=True),
            R("battery_h", "ge", 30, say="It has to last a long-haul day: 30 hours."),
            R("anc", "eq", True, say="Noise cancelling for flights."),
        ),
        frozenset({"hs-01"}),
        ("unasked",),
    ),
    Episode(
        "ho-lap-consultant",
        "held_out",
        "laptops",
        1,
        "A lightweight laptop for a consultant who is always on trains, 1.3 kg at most.",
        D("1200"),
        30,
        (
            R("weight_kg", "le", D("1.3"), stated=True),
            R("battery_h", "ge", 14, say="A full day unplugged: 14 hours."),
            R("os", "eq", "Windows", holder="team", say="Client systems need Windows."),
        ),
        frozenset({"lap-01"}),
        ("unasked",),
        team="IT",
    ),
    Episode(
        "ho-tv-training-decline",
        "held_out",
        "tvs",
        2,
        "Two 75-inch screens for the training rooms.",
        D("1300"),
        30,
        (
            R("size_in", "eq", 75, stated=True),
            R("hdmi21_ports", "ge", 2, say="Two HDMI 2.1 inputs: laptop and camera."),
            R("os", "eq", "Google TV", holder="team", say="We manage them as Google TV devices."),
        ),
        frozenset(),
        ("correct-decline",),
        team="IT",
    ),
    Episode(
        "ho-tv-reception",
        "held_out",
        "tvs",
        1,
        "A 55-inch Google TV display for reception.",
        D("800"),
        30,
        (
            R("size_in", "eq", 55, stated=True),
            R("os", "eq", "Google TV", stated=True),
            R("dolby_vision", "eq", True, say="The brand reel is Dolby Vision."),
        ),
        frozenset({"tv-05"}),
        ("unasked",),
    ),
]

FROZEN_DIGEST = "1c6e82edd86479eb2c5a16bd92a7aa185077cd8736f62d806ed6e04d96b8772e"
