"""podium's colour for each of the four states, on the strip and on Now, and the strip's words that wrap (Request 99, PLAN.md "`podium`'s
strip and Now in colour, and words that wrap"). Rows are invented. The colours are pinned by figures (WCAG relative luminance) read from
the page's own style, so that a change of shade that makes the words hard to read, or amber and green alike, is refused."""

import re

import pytest
from test_podium_now import alive, groups, view, waits
from test_podium_strip import WHOLE, strip
from test_podium_view import NOW

from bernstein import nowpage, podium

STATES = ("needs", "project", "working", "idle")
ROWS = [alive("a-needs", asked=True), alive("b-project", **waits(["x-tools"], since=WHOLE, words="waiting for x-tools: y")),
        alive("c-working", status="busy"), alive("d-idle")]


def css():
    return podium.page("x")


def palette(dark):
    """{--name: #colour} of the light form, or the dark form laid over it."""
    text = css()
    light = dict(re.findall(r"(--[\w-]+): (#[0-9A-Fa-f]{6})", text.split("@media (prefers-color-scheme: dark)")[0]))
    if not dark:
        return light
    block = re.search(r"@media \(prefers-color-scheme: dark\) \{\s*:root \{(.*?)\}", text, re.DOTALL).group(1)
    return dict(light, **dict(re.findall(r"(--[\w-]+): (#[0-9A-Fa-f]{6})", block)))


def lum(colour):
    channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def ratio(a, b):
    high, low = sorted((lum(a), lum(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


# --- the marks: one class for each group, on the entry and on the heading, on both pages ---

def test_on_now_each_entry_and_each_heading_carries_its_own_groups_class_and_no_other():
    html = view(ROWS)
    assert re.findall(r'<h2 class="g-(\w+)">', html) == list(STATES)
    marked = {m.group(2): m.group(1) for m in re.finditer(r'<li class="sess g-(\w+)" data-project="([^"]+)"', html)}
    assert marked == {"a-needs": "needs", "b-project": "project", "c-working": "working", "d-idle": "idle"}
    assert {k: [marked[p] for p in v] for k, v in groups(html).items()} == {s: [s] for s in STATES}


def test_on_the_strip_each_entry_and_each_heading_carries_its_own_groups_class_and_no_other():
    html = strip(ROWS)
    assert re.findall(r'<h2 class="g-(\w+)">', html) == list(STATES)
    marked = {m.group(2): m.group(1) for m in re.finditer(r'<li class="sl g-(\w+)" data-project="([^"]+)"', html)}
    assert marked == {"a-needs": "needs", "b-project": "project", "c-working": "working", "d-idle": "idle"}


def test_the_headings_and_their_counts_stay_so_that_no_state_is_told_by_colour_alone():
    for html in (view(ROWS), strip(ROWS)):
        assert re.findall(r"<h2[^>]*>([^<]+)</h2>", html) == ["Needs you (1)", "Waiting on a project (1)", "Working (1)", "Idle (1)"]


# --- the palette ---

@pytest.mark.parametrize("dark", [False, True])
def test_the_main_words_are_at_least_seven_to_one_on_every_tint_and_the_grey_and_links_four_and_a_half(dark):
    p = palette(dark)
    for state in STATES:
        tint = p[f"--{state}-tint"]
        assert ratio(p["--ink"], tint) >= 7, state
        assert ratio(p["--muted-on"], tint) >= 4.5, state
        assert ratio(p["--link-on"], tint) >= 4.5, state


@pytest.mark.parametrize("dark", [False, True])
def test_each_heading_colour_is_at_least_four_and_a_half_to_one_on_the_page(dark):
    p = palette(dark)
    for state in STATES:
        assert ratio(p[f"--{state}-head"], p["--bg"]) >= 4.5, state


@pytest.mark.parametrize("dark", [False, True])
def test_amber_and_green_differ_in_lightness_so_that_red_green_blindness_does_not_hide_them(dark):
    p = palette(dark)
    assert ratio(p["--needs-edge"], p["--working-edge"]) >= 2
    assert ratio(p["--needs-tint"], p["--working-tint"]) >= 1.2


@pytest.mark.parametrize("dark", [False, True])
def test_the_four_edges_are_four_different_colours_and_idle_has_no_fill(dark):
    p = palette(dark)
    assert len({p[f"--{s}-edge"] for s in STATES}) == 4
    assert p["--idle-tint"] == p["--card"]


def test_one_rule_for_each_class_gives_the_same_colours_to_both_pages_and_amber_is_used_by_nothing_else():
    text = css()
    for state in STATES:
        rule = re.search(rf"\.g-{state} \{{([^}}]*)\}}", text).group(1)
        assert f"--g-tint: var(--{state}-tint)" in rule and f"--g-edge: var(--{state}-edge)" in rule and f"--g-head: var(--{state}-head)" in rule
    lines = [line for line in text.splitlines() if "var(--needs-" in line]
    assert lines and all(".g-needs" in line for line in lines)
    strips = [line for line in text.splitlines() if line.startswith('body[data-strip="1"]')]
    assert not [line for line in strips if "--accent" in line]


def test_the_entry_has_the_tint_behind_it_and_a_solid_edge_at_its_left_and_the_heading_its_own_colour():
    text = css()
    assert re.search(r"\.sess, body\[data-strip=\"1\"\] \.sl \{[^}]*background: var\(--g-tint\)[^}]*border-left: 5px solid var\(--g-edge\)", text)
    assert re.search(r"h2\.g-needs, h2\.g-project, h2\.g-working, h2\.g-idle \{ color: var\(--g-head\); \}", text)


# --- the words wrap ---

def test_the_strip_s_words_wrap_with_no_ellipsis_and_no_nowrap_but_on_how_long():
    lines = [line for line in css().splitlines() if line.startswith('body[data-strip="1"]') and ".words.doing" not in line]       # Request 111: the one line of what a session at work is at is cut
    found = "\n".join(lines)
    assert "text-overflow" not in found
    assert [line for line in lines if "nowrap" in line and ".when" not in line] == []
    assert re.search(r"\.slink \.when \{[^}]*white-space: nowrap", found)
    assert re.search(r"\.slink \{[^}]*overflow-wrap: anywhere", found)


def test_a_status_of_sixty_characters_and_a_long_name_and_one_long_word_are_all_in_the_markup_whole():
    word = "w" * 60
    long = "waiting for z-tools: " + word
    html = strip([alive("a-very-long-project-name-that-is-longer-than-the-strip", **waits(["z-tools"], since=WHOLE, words=long)),
                  alive("b", **waits(["x-tools"], since=WHOLE, words="waiting for x-tools: " + "q" * 60))])
    assert word in html and "q" * 60 in html and "a-very-long-project-name-that-is-longer-than-the-strip" in html
    assert "…" not in html and "..." not in html


def test_an_entry_with_a_link_has_no_hover_text_and_one_without_says_so_there():
    linked = nowpage.strip_view([alive("a")], NOW, token="t")
    plain = nowpage.strip_view([dict(alive("a"), session=None)], NOW, token="t")
    assert "title=" not in re.search(r'<a class="slink".*?</a>', linked, re.DOTALL).group(0)     # the symbols beside it have their own (Request 104)
    assert '<span class="slink" title="link not known">' in plain


# --- found by breaking the code on purpose (kept-scripts/2026-12-19-break-99-on-purpose.py) ---

@pytest.mark.parametrize("dark", [False, True])
def test_amber_is_warm_blue_violet_is_cool_and_green_is_green_in_every_tint_and_edge(dark):
    p = palette(dark)

    def rgb(name):
        return tuple(int(p[name][i:i + 2], 16) for i in (1, 3, 5))

    for kind in ("tint", "edge"):
        r, g, b = rgb(f"--needs-{kind}")
        assert r > g > b, kind                                  # amber: red most, blue least
        r, g, b = rgb(f"--project-{kind}")
        assert b > r and b > g, kind                            # blue-violet
        r, g, b = rgb(f"--working-{kind}")
        assert g > r and g > b, kind                            # green


def test_the_words_on_a_tint_use_the_grey_and_the_link_colour_made_for_tints_on_now_and_on_the_strip():
    text = css()
    assert re.search(r"\.sess \.said \{ color: var\(--muted-on\)", text) and re.search(r"\.sess \.small \{[^}]*color: var\(--muted-on\)", text)
    assert re.search(r"a\.to, button\.to \{[^}]*color: var\(--link-on\)", text)
    assert re.search(r'body\[data-strip="1"\] \.slink \.line \{[^}]*color: var\(--muted-on\)', text)
