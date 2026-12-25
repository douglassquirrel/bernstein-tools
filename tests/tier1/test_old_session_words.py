"""What conduct restart knows of the old session where the stop failed though the handover came (gardener's reading of Request 61, A)."""

import pytest

from bernstein import conduct

WAITING = "waiting for the code"


@pytest.mark.xfail(strict=True, reason=WAITING)
@pytest.mark.parametrize(("there", "old", "expected"), [
    ([], {"a"}, (True, "")),
    ([], None, (True, "")),
    ([{"id": "a"}], {"a"}, (False, "its old session is still open")),
    ([{"id": "b"}], {"a"}, (True, "")),                                                # another one: conduct start's own check meets it
    ([{"id": "b"}], None, (False, "its old session is still open")),                   # which were there before is not known
    (None, {"a"}, (False, "whether its old session is still open is not known (no answer)")),
])
def test_the_old_session_is_gone_or_open_or_not_known(there, old, expected):
    assert conduct.old_session(there, "no answer", old) == expected
