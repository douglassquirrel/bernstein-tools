"""What a card under Working says (Request 111, PLAN.md question 162): the few words `conduct status --json` gives in `live.doing` in place of
"working", on one line cut with an ellipsis, as text; the rest (the task, the step and its place in the plan, the newest call, the status reported)
on the hover. On the strip and on the Now page, for bernstein's own card too. A session that is not at work says what it did; with no words it says
"working" as before. Rows and words are invented."""

import re

import pytest
from test_podium_now import TOKEN, alive, without
from test_podium_strip import entry, strip, text
from test_podium_view import NOW

from bernstein import nowpage

DOING = {"words": "Write the code", "kind": "plan", "task": "Building the export, tests first", "step": 2, "of": 3,
         "step_words": "Write the code", "call": "Run the whole suite and lint", "reported": None}


def busy(name="b", doing=DOING, **more):
    row = alive(name, status="busy", **more)
    row["live"] = dict(row["live"], doing=doing)
    return row


def strip_of(*rows):
    return strip(list(rows))


def test_a_busy_session_says_what_it_is_working_on_on_the_strip_in_place_of_working():
    assert text(entry(strip_of(busy()), "b")) == "b Write the code"
    assert text(entry(strip_of(busy(doing=None)), "b")) == "b working"


def test_the_words_are_one_line_with_an_ellipsis_and_carry_the_hover_with_the_rest():
    html = strip_of(busy())
    found = entry(html, "b")
    assert 'class="words doing"' in found
    title = re.search(r'class="words doing" title="([^"]*)"', found).group(1)
    for said in ("Task: Building the export, tests first", "Step 2 of 3: Write the code", "Newest call: Run the whole suite and lint"):
        assert said in title, said
    assert "It reported" not in title


def test_what_the_session_reported_is_on_the_hover_too_and_a_card_with_only_a_call_has_only_that():
    reported = dict(DOING, kind="reported", words="running: the nightly build", reported="running: the nightly build")
    assert "It reported: running: the nightly build" in entry(strip_of(busy(doing=reported)), "b")
    call = {"words": "Check the diff", "kind": "call", "task": None, "step": None, "of": None, "step_words": None, "call": "Check the diff",
            "reported": None}
    title = re.search(r'class="words doing" title="([^"]*)"', entry(strip_of(busy(doing=call)), "b")).group(1)
    assert title == "Newest call: Check the diff"


def test_the_words_and_the_hover_are_text_never_markup():
    odd = dict(DOING, words='Fix <b>the</b> "quote" & more', task="<i>t</i>", step_words="<u>s</u>", call="<script>x</script>")
    html = strip_of(busy(doing=odd))
    assert "<b>" not in html and "<i>t" not in html and "<u>" not in html and "<script>x" not in html
    assert "Fix &lt;b&gt;the&lt;/b&gt; &quot;quote&quot; &amp; more" in html


@pytest.mark.parametrize("odd", [None, "words", 5, [], {}, {"words": ""}, {"words": "   "}, {"words": 7}, {"words": None, "kind": "plan"}])
def test_words_that_are_not_words_are_working_as_before_and_never_an_error(odd):
    assert text(entry(strip_of(busy(doing=odd)), "b")) == "b working"
    assert "working" in nowpage.now_view([busy(doing=odd)], NOW, token=TOKEN)


def test_the_now_page_says_the_words_too_with_the_hover_and_bernsteins_own_card_the_same():
    html = nowpage.now_view([busy("bernstein"), busy("other", doing=dict(DOING, words="Reading the request"))], NOW, token=TOKEN)
    assert html.count('class="said doing"') == 2 and "Write the code" in html and "Reading the request" in html
    assert "Step 2 of 3: Write the code" in html and ">working<" not in html


def test_only_a_session_at_work_has_words_one_that_waits_or_is_idle_says_what_it_did_before():
    idle = alive("i")
    idle["live"] = dict(idle["live"], doing=DOING)
    waiting = alive("w", status="waiting", tool="AskUserQuestion")
    waiting["live"] = dict(waiting["live"], doing=DOING)
    html = strip_of(idle, waiting)
    assert "Write the code" not in html and "doing" not in html


def test_the_background_job_of_a_session_that_is_not_busy_is_as_it_was_and_a_busy_one_with_words_has_them_first():
    job = alive("j", status="idle")
    job["live"] = dict(job["live"], doing=DOING, working={"background": True, "kinds": ["job"], "label": "the seven items", "seconds": 120})
    assert "in the background: the seven items" in text(entry(strip_of(job), "j"))
    assert "Write the code" not in text(entry(strip_of(job), "j"))
    assert text(entry(strip_of(busy()), "b")).startswith("b Write the code")


def test_the_style_keeps_the_words_to_one_line_with_an_ellipsis():
    from bernstein import podium
    css = podium.page("x", current="now", token="s", strip=True).split("</style>")[0]
    assert re.search(r"\.words\.doing[^}]*text-overflow: ellipsis", css) and re.search(r"\.words\.doing[^}]*white-space: nowrap", css)
    assert re.search(r"\.said\.doing[^}]*text-overflow: ellipsis", css)


def test_a_project_with_no_session_has_no_card_and_so_no_words():
    assert 'class="words doing"' not in strip_of(without("n"))


def test_on_the_now_page_too_the_words_and_the_hover_are_text_never_markup():
    odd = dict(DOING, words='Fix <b>the</b> "quote" & more', task="<i>t</i>", step_words="<u>s</u>", call="<script>x</script>")
    html = nowpage.now_view([busy(doing=odd)], NOW, token=TOKEN)
    assert "<b>" not in html and "<i>t" not in html and "<u>" not in html and "<script>x" not in html
    assert "Fix &lt;b&gt;the&lt;/b&gt; &quot;quote&quot; &amp; more" in html and "Newest call: &lt;script&gt;x&lt;/script&gt;" in html
