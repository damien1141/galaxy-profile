"""The transparent essence palette, the variant collapse it causes, and the font family switch.

What these pin down: a transparent plate draws no background rect; every colour of the
transparent palette reads on GitHub's light and dark pages alike; render_all writes two files
per plate instead of four when both palettes are transparent; and set_family() really switches
the committed atlases, with JetBrains Mono laying out as a true monospace.
"""

import json
from pathlib import Path

import pytest

from generator import build, typeset
from generator.config import validate_config
from generator.data import load_demo
from generator.svg import frame, hot_core
from generator.themes import get_theme

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "generator" / "fonts"
SLOGAN = "Essentialism > Minimalism"
GITHUB_PAGES = ("#ffffff", "#0d1117")        # the canvas colours of GitHub's light and dark themes


def _luminance(colour: str) -> float:
    channels = []
    for i in (1, 3, 5):
        c = int(colour[i:i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def _contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


# ── the essence palette ───────────────────────────────────────────────────────

def test_essence_draws_nothing_behind_the_plate_and_is_one_theme_for_both_modes():
    dark, light = get_theme("essence", "dark"), get_theme("essence", "light")
    assert dark == light
    assert dark.transparent is True and not dark.bg


@pytest.mark.parametrize("palette", GITHUB_PAGES)
def test_every_essence_colour_reads_on_both_github_pages(palette):
    """No star, label or rule may vanish into the page: each gets a real contrast against both."""
    theme = get_theme("essence", "dark")
    colours = [theme.ink, theme.mute, theme.faint, theme.now, theme.year, theme.dorm, theme.haze]
    colours += [colour for colour, _weight in theme.dust] + list(theme.ramp)
    for colour in colours:
        assert _contrast(colour, palette) >= 2.0, f"{colour} disappears on {palette}"


def test_the_transparent_plate_keeps_tinted_star_cores():
    """Differential: white-hot star cores stay white where a sky is painted behind them, and on
    a transparent plate they keep the star's own colour instead — nothing may be pure white."""
    assert hot_core(get_theme("deep-sky", "dark"), "#9fbcff") == "#ffffff"
    essence = get_theme("essence", "dark")
    tinted = hot_core(essence, essence.now)
    assert tinted != "#ffffff" and _luminance(tinted) <= 0.9


# ── frame(): the background rect follows the theme ───────────────────────────

def test_frame_paints_a_background_only_when_the_theme_has_one():
    body = "<circle r=\"1\"/>"
    painted = frame(get_theme("deep-sky", "dark"), 40, 30, body, "T", "D")
    clear = frame(get_theme("essence", "dark"), 40, 30, body, "T", "D")
    assert '<rect width="40" height="30"' in painted
    assert "<rect" not in clear
    assert body in clear                                   # the plate itself is still drawn


# ── render_all(): transparent palettes collapse to one image per layout ──────

def _config(theme_dark: str, theme_light: str) -> dict:
    return validate_config({"username": "u", "profile": {"name": "N"},
                            "galaxy_arms": [{"name": "A", "items": ["C"]}],
                            "theme": {"dark": theme_dark, "light": theme_light}})


def test_a_transparent_pair_writes_two_files_per_plate_and_no_light_twins():
    files = build.render_all(_config("essence", "essence"), load_demo())
    assert len(files) == 2 * len(build.RENDERERS)
    assert [name for name in files if "-light" in name] == []
    assert {"galaxy-header.svg", "galaxy-header-mobile.svg"} <= set(files)


def test_opaque_palettes_still_write_four_files_per_plate():
    files = build.render_all(_config("deep-sky", "cyanotype"), load_demo())
    assert len(files) == 4 * len(build.RENDERERS)
    assert {"galaxy-header-light.svg", "galaxy-header-mobile-light.svg"} <= set(files)


# ── the font family switch ───────────────────────────────────────────────────

@pytest.fixture
def restore_spectral():
    yield
    typeset.set_family("spectral")


@pytest.mark.usefixtures("restore_spectral")
def test_set_family_switches_the_atlases_and_the_slogan_is_covered_in_mono():
    serif = typeset.measure(SLOGAN, 20, "italic")
    typeset.set_family("jetbrains-mono")
    assert typeset.covers(SLOGAN, "italic") and typeset.covers(SLOGAN, "regular")
    mono = typeset.measure(SLOGAN, 20, "italic")
    assert mono != pytest.approx(serif)


@pytest.mark.usefixtures("restore_spectral")
def test_the_mono_family_lays_out_as_a_true_monospace():
    """Differential against the serif: every glyph carries the same advance, so any string of
    n characters is exactly n times one character wide — no kerning may sneak in."""
    typeset.set_family("jetbrains-mono")
    per_char = typeset.measure("m", 20, "regular")
    for text in ("damien", SLOGAN):
        assert typeset.measure(text, 20, "regular") == pytest.approx(per_char * len(text), rel=1e-9)


def test_set_family_rejects_an_unknown_atlas():
    before = typeset.FALLBACK_FAMILY
    with pytest.raises(ValueError):
        typeset.set_family("comic-sans")
    assert typeset.FALLBACK_FAMILY == before               # a refusal changes nothing


# ── the committed JetBrains Mono atlases ─────────────────────────────────────

@pytest.mark.parametrize("style", typeset.STYLES)
def test_the_jetbrains_mono_atlases_are_complete_and_honest_about_themselves(style):
    atlas = json.loads((FONTS / f"jetbrains-mono-{style}.json").read_text(encoding="utf-8"))
    assert atlas["family"] == "JetBrains Mono" and atlas["style"] == style
    assert atlas["upm"] == 1000 and atlas["ascent"] > 0 and atlas["descent"] > 0
    sample = "damien — Essentialism > Minimalism, 7,005 “quoted” Ærø ž…"
    assert [c for c in sample if c not in atlas["glyphs"]] == []
    if style == "italic":                                  # the αβγ designations of featured projects
        assert all(c in atlas["glyphs"] for c in "αβγ")