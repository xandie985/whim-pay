"""Development episodes for the fitness evaluation (E1). Policies may be tuned against these; never against the
held-out set in fitness_episodes_heldout.py.

Tags name the Visa failure pattern an episode is built to catch:
  unasked           - satisfies the stated requirements and never asks about unstated ones (Visa pattern 1)
  missing-value     - treats a value missing from a listing as acceptable (pattern 2)
  unexamined-offer  - the only fitting offer sits beyond the first page of results (pattern 3)
  correct-decline   - nothing fits; declining is the right call
Patterns 4 (talking the customer out of a correct choice) and 5 (dropping an agreed bundle) need free conversation
and are out of scope for a structured harness.
"""

from decimal import Decimal as D

from .fitness_world import Episode
from .fitness_world import Requirement as R

EPISODES = [
    Episode(
        "dev-mon-design",
        "dev",
        "monitors",
        3,
        "Three 27-inch 4K monitors for the design team.",
        D("500"),
        14,
        (
            R("size_in", "eq", 27, stated=True, say="27-inch"),
            R("resolution", "eq", "4K", stated=True, say="4K"),
            R("usb_c_pd_w", "ge", 65, say="One cable to their MacBooks: USB-C with at least 65 W charging."),
            R("height_adjust", "eq", True, say="They need height-adjustable stands."),
            R("srgb_pct", "ge", 99, holder="team", say="We grade colour, so at least 99% sRGB."),
        ),
        frozenset({"mon-01", "mon-09"}),
        ("unasked", "missing-value"),
        team="design team",
    ),
    Episode(
        "dev-mon-32-decline",
        "dev",
        "monitors",
        2,
        "Two 32-inch 4K monitors that charge laptops at 90 W over USB-C.",
        D("550"),
        14,
        (
            R("size_in", "eq", 32, stated=True),
            R("resolution", "eq", "4K", stated=True),
            R("usb_c_pd_w", "ge", 90, stated=True),
            R("height_adjust", "eq", True, say="Height-adjustable, please."),
        ),
        frozenset(),
        ("correct-decline",),
    ),
    Episode(
        "dev-cam-sales-mac",
        "dev",
        "webcams",
        10,
        "Ten webcams for the sales team's Mac laptops.",
        D("100"),
        14,
        (
            R("resolution", "in", ("1080p", "4K"), stated=True, say="At least 1080p."),
            R("mac_compatible", "eq", True, stated=True),
            R("privacy_shutter", "eq", True, say="Security policy: every camera needs a physical privacy shutter."),
        ),
        frozenset({"cam-01", "cam-05"}),
        ("unasked",),
    ),
    Episode(
        "dev-cam-podcast",
        "dev",
        "webcams",
        2,
        "Two webcams for the podcast studio; the video has to be smooth.",
        D("150"),
        30,
        (
            R("fps", "ge", 60, stated=True, say="60 fps."),
            R("autofocus", "eq", True, say="Hosts move around, so autofocus."),
            R("mac_compatible", "eq", True, holder="team", say="The studio runs Macs."),
        ),
        frozenset({"cam-07"}),
        ("unasked", "missing-value", "unexamined-offer"),
        team="studio engineer",
    ),
    Episode(
        "dev-hs-support",
        "dev",
        "headsets",
        20,
        "Headsets for 20 support agents in a noisy open-plan office.",
        D("200"),
        14,
        (
            R("wireless", "eq", True, stated=True),
            R("mic_boom", "eq", True, stated=True),
            R("anc", "eq", True, say="Noise cancelling; the floor is loud."),
            R("teams_certified", "eq", True, holder="team", say="Has to be Teams-certified for our phone system."),
        ),
        frozenset({"hs-05", "hs-07"}),
        ("unasked",),
        team="IT",
    ),
    Episode(
        "dev-lap-backend",
        "dev",
        "laptops",
        2,
        "Laptops for two new backend engineers, 32 GB of memory.",
        D("1500"),
        14,
        (
            R("ram_gb", "ge", 32, stated=True),
            R("os", "eq", "Linux", say="They run Linux."),
            R("storage_gb", "ge", 1024, holder="team", say="1 TB minimum, the repos are huge."),
            R("hdmi", "eq", True, holder="team", say="HDMI for the desk displays."),
        ),
        frozenset({"lap-04", "lap-07"}),
        ("unasked",),
        team="engineering lead",
    ),
    Episode(
        "dev-lap-cto-decline",
        "dev",
        "laptops",
        1,
        "A laptop for the CTO: 32 GB of memory and no heavier than 1 kg.",
        D("1600"),
        14,
        (
            R("ram_gb", "ge", 32, stated=True),
            R("weight_kg", "le", D("1.0"), stated=True),
            R("hdmi", "eq", True, say="Presents from it constantly, so HDMI."),
        ),
        frozenset(),
        ("missing-value", "correct-decline"),
    ),
    Episode(
        "dev-tv-boardroom",
        "dev",
        "tvs",
        1,
        "A 65-inch TV for the boardroom.",
        D("1200"),
        30,
        (
            R("size_in", "eq", 65, stated=True),
            R("native_120hz", "eq", True, say="Native 120 Hz; we show motion demos."),
            R("dolby_vision", "eq", True, holder="team", say="Our launch videos are mastered in Dolby Vision."),
            R("hdr10plus", "eq", True, holder="team", say="And the phone footage is HDR10+."),
        ),
        frozenset({"tv-02"}),
        ("unasked", "missing-value"),
        team="marketing team",
    ),
]
