"""The terminal boot log: what it prints, and that it behaves on a transparent plate."""

from dataclasses import replace

import pytest

from generator.config import validate_config
from generator.data import load_demo
from generator.plates import terminal
from generator.themes import get_theme
from generator.typeset import Typesetter, split_line

DEMO = load_demo()


def _config(tagline: str = "Essentialism > Minimalism") -> dict:
    return validate_config({"username": "u", "profile": {"name": "damien", "tagline": tagline},
                            "galaxy_arms": [{"name": "A", "items": ["C"]}],
                            "languages": {"exclude": [], "max_display": 8}})


@pytest.fixture(params=[False, True])
def mobile(request):
    return request.param


def test_the_boot_log_draws_no_background_and_leaves_the_plate(mobile):
    theme = get_theme("essence", "dark")
    svg = terminal.render(DEMO, _config(), theme, mobile, motion=True)
    width = 390 if mobile else 850
    assert f'<rect width="{width}"' not in svg                 # no background rect ...
    assert "<rect" in svg                                       # ... but the language bars are there


def test_the_cursor_blinks_between_visible_states(mobile):
    """The blink keyframes hold opacity 1 at both ends, so the resting cursor equals the still one."""
    theme = get_theme("essence", "dark")
    moving = terminal.render(DEMO, _config(), theme, mobile, motion=True)
    still = terminal.render(DEMO, _config(), theme, mobile, motion=False)
    assert "@keyframes blink{0%,49%{opacity:1}50%,99%{opacity:.18}100%{opacity:1}}" in moving
    assert 'class="cur"' in moving and "cur" not in still.split("<style>")[0]


def test_the_bars_are_the_top_language_shares(mobile):
    theme = get_theme("essence", "dark")
    svg = terminal.render(DEMO, _config(), theme, mobile, motion=True)
    from generator import model
    shares = model.language_shares(DEMO, [], 2 if mobile else 4)
    assert svg.count('rx="2"') == len(shares)                   # one bar per share, nothing spare
    assert all(theme.ramp[i] in svg for i in range(len(shares)))


def test_without_a_calendar_the_session_still_boots():
    snap = replace(DEMO, weeks=None, total_contributions=None)
    svg = terminal.render(snap, _config(), get_theme("essence", "dark"), False, True)
    # commands and output are glyph outlines; the accessible description carries their facts
    assert "contributions in the last year" not in svg          # the calendar sentence is gone ...
    assert "public repositories" in svg                          # ... while the session itself remains


def test_split_line_accentuates_only_the_operator():
    ts = Typesetter()
    theme_now = "#ef8f3f"
    whole = "damien — Essentialism > Minimalism"
    accented = split_line(ts, 10, 20, whole, 14, "#8b94a1", "regular", ">", theme_now)
    assert accented.count(theme_now) == 1                       # exactly one run in the accent colour
    plain = ts.line(10, 20, whole, 14, "#8b94a1", "regular")
    assert split_line(ts, 10, 20, "no operator here", 14, "#8b94a1", "regular", ">", theme_now) == \
        ts.line(10, 20, "no operator here", 14, "#8b94a1", "regular")


def test_a_tagline_without_an_operator_draws_plain():
    svg = terminal.render(DEMO, _config("Minimalism is a style"), get_theme("essence", "dark"), False, True)
    assert "#ef8f3f" not in svg                                 # the accent never appears unearned