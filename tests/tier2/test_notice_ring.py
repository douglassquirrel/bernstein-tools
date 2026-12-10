"""notice --ring: after the notices are sent, each project sent one is rung as conduct ring rings (PLAN.md, "`conduct ring`
and `notice --ring`", Settled 195), without its "nothing waits" check: the notice is what waits. Names are invented."""

import json

from test_conduct_live import NAME, listed
from test_conduct_live_verbs import claws
from test_notice import notice, waits_unread

from bernstein import bell

SUBJECT = "Notice: the Mac is on battery"


def two(world, tmp_path, soups="idle", stews="busy"):
    folders = claws(world, soups="fresh", stews="fresh", pace="relaxed")
    world.live([listed(folders[0], name=NAME, status=soups), listed(folders[1], name="stews · 18 October", status=stews)])
    (tmp_path / "body.md").write_text("News for {{PROJECT}}: the Mac is on battery.\n", encoding="utf-8")
    return ("--subject", SUBJECT, "--body", str(tmp_path / "body.md"))


def calls(world):
    return [(c["prog"], c["args"][0]) for c in world.calls() if c["prog"] in ("lobster-mail", "claude")
            and c["args"][0] in ("send", "-p")]


def test_ring_sends_every_notice_first_then_rings_each_project_sent_one_once(world, tmp_path):
    argv = two(world, tmp_path)
    code, out, err = notice(world, *argv, "--ring", "soups-tools", "stews-tools")
    assert (code, err) == (0, "")
    assert calls(world) == [("lobster-mail", "send")] * 2 + [("claude", "-p")] * 2
    assert out.endswith(f'Rang soups-tools\'s session ("{NAME}", idle): the line was delivered.\n'
                        'Rang stews-tools\'s session ("stews · 18 October", busy): the line is queued behind its turn.\n')
    rings = [c for c in world.calls() if c["prog"] == "claude" and c["args"][:1] == ["-p"]]
    assert [json.loads(next(ln for ln in c["stdin"].splitlines() if ln.startswith("{")))["message"] for c in rings] == (
        [bell.LINE] * 2)


def test_the_dry_run_says_whom_it_would_ring_and_sends_and_rings_nothing(world, tmp_path):
    argv = two(world, tmp_path)
    code, out, err = notice(world, *argv, "--ring", "--dry-run", "soups-tools", "stews-tools")
    assert (code, err) == (0, "")
    assert (f'Would ring soups-tools\'s session ("{NAME}", idle) with this line: {bell.LINE}\n'
            f'Would ring stews-tools\'s session ("stews · 18 October", busy) with this line: {bell.LINE}\n'
            "Dry run: nothing was sent.\n") in out
    assert calls(world) == []


def test_a_project_that_already_had_it_unread_is_neither_sent_nor_rung(world, tmp_path):
    argv = two(world, tmp_path)
    waits_unread(world, "soups-tools", "m-old", "News for soups-tools: the Mac is on battery.\n", subject=SUBJECT)
    code, out, err = notice(world, *argv, "--ring", "soups-tools", "stews-tools")
    assert (code, err) == (0, "")
    assert calls(world) == [("lobster-mail", "send"), ("claude", "-p")]
    assert "Rang stews-tools's session" in out and "Rang soups-tools's" not in out


def test_one_at_a_question_is_rung_too_and_a_failed_ring_is_exit_6_after_all_is_sent(world, tmp_path):
    argv = two(world, tmp_path, soups="waiting")
    assert notice(world, *argv, "--ring", "soups-tools")[1].endswith(           # Settled 196
        f'Rang soups-tools\'s session ("{NAME}", waiting): the line waits until its question is answered.\n')
    world.fail("claude:auth")
    code, out, err = notice(world, *argv, "--ring", "stews-tools")
    assert code == 6 and "Rang " not in out
    assert err.startswith('notice: stews-tools\'s session ("stews · 18 October", busy) was not rung: ')


def test_without_ring_nothing_is_rung_or_looked_at(world, tmp_path):
    argv = two(world, tmp_path)
    assert notice(world, *argv, "soups-tools")[0] == 0
    assert [c for c in world.calls() if c["prog"] == "claude"] == []
