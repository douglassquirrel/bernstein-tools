"""The Dream message of `conduct dream --until-work`: a dream that breaks off for real work and is taken up again when idle
(PLAN.md, Settled 248; Request 134). The other dream's message is pinned in test_conduct_text.py and must not change."""

import datetime

import pytest
from test_conduct_text import DREAM_DORMANT, MORNING

pytestmark = pytest.mark.xfail(strict=True, reason="waiting for the code")

HEAD = """Dream (from bernstein, 18 October 2026).

Squirrel has asked this session to dream until 10:40 UTC (60 minutes) while it has nothing else to do: to look
back over its recent work and write down proposals for him to review. Proposals only: change nothing else.
**This dream gives way to real work.** In his words: "we should interrupt the dreams (wake the dreamer) as
soon as real work arrives".

1. Say so, and keep your ordinary mail watch. Note the status you report now, if any, then run
   lobster-mail status --as recipes --session <your session>
   dreaming --until 2026-10-18T10:40:00Z. Leave your watch or your check-ins as they are, for every
   sender and at your own pace; where a background command cannot run, run
   lobster-mail checkin --as recipes --session <your session> between steps.
2. Real work breaks the dream off at once: mail you would act on or report (a request, a reply you were
   waiting for, a job's result, a notice, anything from bernstein), a word from Squirrel in your chat, or
   a command of your own coming back with something to do. Finish the sentence you are writing in the
   dream file, run lobster-mail status --as recipes --session <your session> --clear, and do the work as
   your rules say. A watch that returns with nothing new is not work: start it again and dream on. A Stop
   from bernstein ends the dream: write what you have, then do the Stop.
3. When you are idle again before 10:40 UTC, take the dream up where you left off, not from the top: report
   dreaming again as in step 1, with the same time. The finish time does not move.
"""
LAST = """8. Note the times as you go (date -u): when the dream began, broke off, was taken up again and ended.
   Times only, never what the work was. At 10:40 UTC, or when the work that broke it off ends after that,
   the dream is over. Do not go dormant and do not hand over. Clear the status, or set again the one
   you noted in step 1 if it still holds. Reply to this message with the files written, a line on each,
   and those times, and tell Squirrel in chat, in a line, with no question. Then go back to what you were
   doing before: your ordinary watch and pace, and your questions to him as they stood.
"""


def test_the_message_of_a_dream_that_gives_way_to_work_whole():
    from bernstein.conduct import dream_message
    shared = DREAM_DORMANT[DREAM_DORMANT.index("2. Read what has happened"):DREAM_DORMANT.index("6. At the end")]
    for old, new in (("5. ", "7. "), ("4. ", "6. "), ("3. ", "5. "), ("2. ", "4. ")):
        shared = shared.replace("\n" + old, "\n" + new) if old != "2. " else new + shared[len(old):]
    assert dream_message("recipes", MORNING, 60, "work") == HEAD + shared + LAST


def test_it_keeps_the_ordinary_watch_and_never_goes_dormant_or_stops_whatever_quiet_watch_there_is():
    from bernstein.conduct import dream_message
    text = dream_message("recipes-tools", MORNING, 60, "work", watch="WATCH-LINE")
    assert "--from bernstein" not in text and "unclaimed" not in text and "WATCH-LINE" not in text
    assert "go dormant: run" not in text and "relaxed" not in text and "hand over and stop" not in text
    assert text.count("--as recipes-tools ") == 3 and "{" not in text


def test_a_finish_time_on_another_day_is_said_with_its_day_everywhere():
    from bernstein.conduct import dream_message
    late = datetime.datetime(2026, 10, 18, 23, 30, tzinfo=datetime.timezone.utc)
    text = dream_message("recipes", late, 90, "work")
    assert text.count("01:00 UTC on 19 October 2026") == 4 and "dreaming --until 2026-10-19T01:00:00Z." in text
