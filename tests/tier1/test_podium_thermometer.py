"""podium's context thermometer on the strip and on Now (Request 101, PLAN.md "`podium`'s context thermometer"): a bar along the bottom
edge of each session's box, filled from the left by `context.percent`, one colour for the whole fill, two marks at 50% and 80%, the figure
beside the bar it labels from 50%. Rows are invented. The colours are pinned by figures (WCAG relative luminance) read from the
page's own style, as test_podium_colour does."""

import re

import pytest
from test_podium_colour import css, lum, palette, ratio
from test_podium_now import alive, view, waits
from test_podium_strip import WHOLE, entry, strip

from bernstein import nowpage


def ctx(percent, **more):
    return dict({"percent": percent, "tokens": 1000 * percent if isinstance(percent, int) else 0, "window": 200000, "warn": False}, **more)


def row(name="soups-tools", percent=57, **more):
    return alive(name, context=ctx(percent), **more)


def text(html):
    return " ".join(re.sub(r"<[^>]*>", " ", html).split())


def now_li(html, project):
    return re.search(rf'<li class="sess[^"]*" data-project="{re.escape(project)}">(.*?)</li>', html, re.DOTALL).group(0)


# --- the figure the page goes by ---

@pytest.mark.parametrize("given, said", [(0, 0), (1, 1), (49, 49), (50, 50), (79, 79), (80, 80), (100, 100), (137, 137)])
def test_the_percent_is_the_whole_number_conduct_gives_even_over_a_hundred(given, said):
    assert nowpage.context_percent({"context": ctx(given)}) == said


@pytest.mark.parametrize("found", [None, "57%", 57, [], {}, {"percent": None}, {"percent": "57"}, {"percent": True}, {"percent": -1},
                                   {"percent": 57.5}])
def test_anything_but_a_whole_number_is_no_figure(found):
    assert nowpage.context_percent({"context": found}) is None
    assert nowpage.context_percent({}) is None


# --- the colour of the fill: the figure's own, steadily from blue towards orange, red from 80% ---

@pytest.mark.parametrize("percent, light, dark", [
    (0, "#3D7BFF", "#3D7BFF"), pytest.param(10, "#5F8EF0", "#5F8EF0", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")), pytest.param(25, "#92A9DA", "#92A9DA", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")), pytest.param(35, "#B4BCCB", "#B4BCCB", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")),
    pytest.param(45, "#DABF72", "#DABF72", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")), pytest.param(50, "#ECC046", "#ECC046", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")), pytest.param(55, "#FFC21A", "#FFC21A", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")),
    pytest.param(60, "#FFB31A", "#FFB31A", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")), (79, "#FF7A1A", "#FF7A1A"), (80, "#E5252A", "#E5252A"),
    (85, "#E5252A", "#E5252A"), (100, "#E5252A", "#E5252A"), (137, "#E5252A", "#E5252A")])
def test_the_fill_has_one_colour_taken_from_its_figure_in_the_light_form_and_the_dark(percent, light, dark):
    assert nowpage.fill_colours(percent) == (light, dark)


def rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


def apart(one, other):
    return sum((a - b) ** 2 for a, b in zip(rgb(one), rgb(other))) ** 0.5


def test_from_nearly_empty_to_79_the_fill_goes_from_blue_through_teal_and_amber_to_orange():
    red, green, blue = rgb(nowpage.fill_colours(0)[0])
    assert blue > 200 and blue > red + 100
    red, green, blue = rgb(nowpage.fill_colours(79)[0])
    assert red == 255 and green < 140 and blue < 60 and red - green > 100


def test_the_fill_is_never_the_colour_it_had_ten_points_before_so_that_its_growth_can_be_seen_from_the_colour_too():
    assert all(apart(nowpage.fill_colours(p)[0], nowpage.fill_colours(p - 10)[0]) >= 20 for p in range(10, 80))


def test_blue_amber_orange_and_red_at_10_45_60_and_85_are_plainly_different_from_each_other():
    shown = [nowpage.fill_colours(p)[0] for p in (10, 45, 60, 85)]
    assert min(apart(a, b) for i, a in enumerate(shown) for b in shown[i + 1:]) >= 55


def test_red_from_80_is_plainly_different_from_the_orange_of_79():
    assert apart(nowpage.fill_colours(79)[0], nowpage.fill_colours(80)[0]) >= 80


@pytest.mark.parametrize("dark", [False, True])
def test_every_fill_is_told_from_the_empty_track_at_three_to_one_or_better(dark):
    track = palette(dark)["--therm-track"]
    worst = min(ratio(nowpage.fill_colours(p)[1 if dark else 0], track) for p in range(151))
    assert worst >= 3.0, worst


@pytest.mark.parametrize("dark", [False, True])
@pytest.mark.parametrize("tint", ["--needs-tint", "--project-tint", "--working-tint", "--idle-tint", "--new-tint"])
def test_the_bar_s_edge_is_told_from_every_box_tint_at_three_to_one_or_better(dark, tint):
    colours = palette(dark)
    if tint not in colours:
        pytest.skip("no such tint yet")
    assert ratio(colours["--ink"], colours[tint]) >= 3.0


@pytest.mark.parametrize("dark", [False, True])
def test_the_empty_track_is_dark_in_both_forms_so_that_every_bright_fill_stands_out_of_it(dark):
    assert lum(palette(dark)["--therm-track"]) < 0.03


@pytest.mark.parametrize("dark", [False, True])
def test_the_marks_are_told_from_the_fill_and_from_the_empty_track(dark):
    colours = palette(dark)
    mark = colours["--therm-mark"]
    assert ratio(mark, colours["--therm-track"]) >= 3.0
    assert min(ratio(mark, nowpage.fill_colours(p)[1 if dark else 0]) for p in range(151)) >= 1.5


# --- the bar ---

@pytest.mark.parametrize("percent", [0, 1, 49, 50, 79, 80, 100, 137])
def test_each_box_has_one_bar_filled_to_its_figure_and_never_wider_than_its_track(percent):
    html = view([row(percent=percent)])
    li = now_li(html, "soups-tools")
    assert len(re.findall(r'class="therm"', li)) == 1
    assert f'style="--p:{min(percent, 100)}%;' in li
    fill, dark = nowpage.fill_colours(percent)
    assert f"--t:{fill};--td:{dark}" in li


def test_the_bar_has_two_marks_across_it_at_50_and_at_80_and_nothing_else_inside_it_is_read_out():
    li = now_li(view([row()]), "soups-tools")
    marks = re.findall(r'<i class="mark" style="left:(\d+)%"></i>', li)
    assert marks == ["50", "80"]
    bar = re.search(r'<span class="therm".*?</span></span>', li, re.DOTALL).group(0)
    assert bar.count("aria-label=") == 1 and bar.count('role="img"') == 1


@pytest.mark.parametrize("percent", [0, 49, 50, 57, 100, 137])
def test_a_screen_reader_is_told_the_figure_once_and_the_eye_s_figure_is_hidden_from_it(percent):
    for html, inside in ((view([row(percent=percent)]), None), (strip([row(percent=percent)]), None)):
        assert html.count(f'aria-label="{percent}% of context"') == 1
        for figure in re.findall(r'<span class="pct[^"]*"([^>]*)>', html):
            assert 'aria-hidden="true"' in figure


def test_the_same_bar_is_on_the_strip_and_on_now_for_an_interactive_and_a_background_session():
    background = row("b-back", percent=82)
    background["live"] = dict(background["live"], kind="background")
    for html in (view([row(), background]), strip([row(), background])):
        assert html.count('class="therm"') == 2


@pytest.mark.parametrize("found", [None, "57%", {}, {"percent": None}, {"percent": True}, {"percent": -4}])
def test_no_figure_is_no_bar_and_nothing_said_on_either_page(found):
    one = alive("soups-tools", context=found)
    for html in (view([one]), strip([one])):
        assert 'class="therm"' not in html and "of context" not in html and 'class="pct' not in html


def test_a_row_with_no_context_key_at_all_has_no_bar_either():
    one = alive("soups-tools")
    assert 'class="therm"' not in view([one]) and 'class="therm"' not in strip([one])


# --- the figure, beside the bar it labels, from 50% ---



@pytest.mark.parametrize("percent, hot", [(0, False), (1, False), (12, False),
                                         (49, False), (50, False), (57, False), (79, False), (80, True),
                                         (100, True), (137, True)])
def test_at_every_level_the_figure_is_said_beside_the_bar_and_red_from_80(percent, hot):
    kind = "pct hot" if hot else "pct"
    for html, found in ((view([row(percent=percent)]), None), (strip([row(percent=percent)]), None)):
        assert f'<span class="{kind}" aria-hidden="true">{percent}%</span>' in html


ROW = r'<span class="thermrow"><span class="therm" role="img" aria-label="57% of context">.*?</span></span><span class="pct" aria-hidden="true">57%</span></span>'


def test_on_the_strip_the_figure_stands_right_beside_the_bar_it_labels_in_the_same_row_and_not_by_the_name():
    html = strip([row(percent=57)])
    assert re.search(ROW, html, re.DOTALL)
    assert '<span class="name">soups-tools</span>' in html


def test_on_now_the_figure_stands_right_beside_the_bar_it_labels_and_the_head_line_has_none():
    li = now_li(view([row(percent=57)]), "soups-tools")
    assert re.search(ROW, li, re.DOTALL)
    assert 'class="pct' not in re.search(r'<div class="head">(.*?)</div>', li, re.DOTALL).group(1)


def test_the_bar_is_the_same_length_in_every_box_whether_or_not_it_has_a_figure_so_that_boxes_can_be_compared():
    row_rule = re.search(r"\.thermrow \{([^}]*)\}", css()).group(1)
    assert re.search(r"padding-right: (\d+)px", row_rule) and int(re.search(r"padding-right: (\d+)px", row_rule).group(1)) >= 32
    assert re.search(r"\.pct \{[^}]*position: absolute[^}]*right: 0", css())


# --- the box's own colour is untouched ---

@pytest.mark.parametrize("make, group", [(lambda: row(asked=True), "needs"),
                                         (lambda: row(**waits(["x-tools"], since=WHOLE, words="waiting for x-tools: y")), "project"),
                                         (lambda: row(status="busy"), "working"), (lambda: row(), "idle")])
def test_the_box_keeps_the_class_of_its_state_and_gains_one_that_makes_room_for_the_bar(make, group):
    for html, pattern in ((view([make()]), rf'<li class="sess g-{group} therm-on"'), (strip([make()]), rf'<li class="sl g-{group} therm-on"')):
        assert re.search(pattern, html)


def test_a_box_with_no_bar_is_exactly_as_it_was():
    assert '<li class="sess g-idle" data-project="soups-tools">' in view([alive("soups-tools")])
    assert '<li class="sl g-idle" data-project="soups-tools">' in strip([alive("soups-tools")])


def test_the_words_never_run_under_the_bar_or_its_figure_whatever_they_wrap_onto():
    sheet = css()
    holder = re.search(r"\.thermrow \{([^}]*)\}", sheet).group(1)
    height = float(re.search(r"height: (\d+)px", holder).group(1))
    bottom = float(re.search(r"bottom: (\d+)px", holder).group(1))
    bar = re.search(r"\.therm \{([^}]*)\}", sheet).group(1)
    assert float(re.search(r"height: (\d+)px", bar).group(1)) == 7 and height >= 14
    room = [float(x) for x in re.findall(r"\.therm-on[^{]*\{[^}]*padding-bottom: (\d+)px", sheet)]
    assert room and min(room) >= height + bottom + 2


def test_nothing_about_the_bar_or_its_row_is_wider_than_the_strip_s_184_points():
    holder = re.search(r"\.thermrow \{([^}]*)\}", css()).group(1).replace(" ", "")
    assert "left:" in holder and "right:" in holder and "width" not in holder
    assert "width" not in re.search(r"\.therm \{([^}]*)\}", css()).group(1)


def test_the_figure_does_not_wrap_and_the_name_is_a_plain_line_again():
    sheet = css()
    assert re.search(r"\.pct \{[^}]*white-space: nowrap", sheet)
    assert re.search(r'\.slink \.name \{[^}]*display: block', sheet)


def test_a_name_holding_markup_is_still_text_beside_the_bar():
    html = strip([row("<b>x</b>", percent=90)])
    assert "&lt;b&gt;x&lt;/b&gt;" in html and "<b>x</b>" not in html


def test_the_bars_on_projects_and_on_fuel_are_not_the_thermometer():
    assert "therm" not in re.search(r"\.facts \.context[^{]*\{[^}]*\}", css()).group(0)


def test_a_box_with_a_low_figure_says_it_beside_its_bar_and_no_more_than_that_on_the_strip():
    assert text(entry(strip([row(percent=12)]), "soups-tools")) == "soups-tools idle 12 min 12%"
