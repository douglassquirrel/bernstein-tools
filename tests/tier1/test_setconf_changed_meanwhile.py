"""set-conf, rename-lobster and promote-lobster write a lobster.conf through setconf.write: one that somebody has changed since it was read is not
written over (gardener's Request 61, G; p6). Everything here is invented."""

import pytest
from test_replacing import tree, write_tree

from bernstein import setconf

WAITING = "waiting for the code"


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_a_file_changed_since_it_was_read_is_left_as_it_is_now(tmp_path):
    write_tree(str(tmp_path), {"lobster.conf": "MODEL=opus\nFOLDERS=~/just-added\n"})
    before = tree(str(tmp_path))
    conf = str(tmp_path / "lobster.conf")
    with pytest.raises(setconf.Stop) as stopped:
        setconf.write(conf, conf + ".set-conf-new", str(tmp_path / "_to_delete" / "x" / "lobster.conf"), b"MODEL=opus\n", b"MODEL=fable\n")
    assert (stopped.value.code, stopped.value.message) == (
        4, (f"{conf} has been changed by somebody else since it was read: it is left as it is now, and nothing this run made is left. Look at it, "
            "and run this again"))
    assert tree(str(tmp_path)) == before
