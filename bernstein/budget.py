"""The template's size budget: common/budget (Request 90, A).

One line a file, `[WAY] FILE MAX_BYTES`; `#` begins a comment; a line with a way beats the general line for that
way. new-lobster --check-template reads it to say which rendered file is over its cap, and conform reads it to say
which of a project's global files is. PLAN.md ("Template and session budgets") is the specification.
"""

import os
from collections import namedtuple

NAME = os.path.join("common", "budget")
# What every session reads at its start, in the order the report gives the total.
ALWAYS_READ = ("CLAUDE.md", "LOBSTER-RULES.md", "START-HERE.txt")

Line = namedtuple("Line", "way file cap number")


def read(template):
    """The text of the template's common/budget, or None when it has none."""
    path = os.path.join(template, NAME)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return f.read()


def parse(text, ways):
    """(lines, faults): each readable line as a Line, and a sentence for each line that cannot be read, naming it.
    ways are the names a line may begin with."""
    lines, faults, seen = [], [], {}
    for number, raw in enumerate(text.splitlines(), start=1):
        said = raw.split("#", 1)[0].strip()
        if not said:
            continue
        where = f'common/budget line {number}: "{said}"'
        words = said.split()
        if len(words) not in (2, 3):
            faults.append(f"{where} is not FILE MAX_BYTES or WAY FILE MAX_BYTES")
            continue
        way = words[0] if len(words) == 3 else None
        file, cap = words[-2:]
        if way is not None and way not in ways:
            faults.append(f"{where}: there is no way called {way}")
        elif not (cap.isascii() and cap.isdigit() and int(cap) > 0):
            faults.append(f"{where}: MAX_BYTES must be a whole number above 0")
        elif (way, file) in seen:
            faults.append(f"{where}: {file} is already given for "
                          + (f"the way {way}" if way else "every way") + f" on line {seen[(way, file)]}")
        else:
            seen[(way, file)] = number
            lines.append(Line(way, file, int(cap), number))
    return lines, faults


def cap_for(lines, way, file):
    """The cap this file has in this way: the way's own line, else the general one, else None."""
    general = None
    for line in lines:
        if line.file == file:
            if line.way == way:
                return line.cap
            if line.way is None:
                general = line.cap
    return general


def files_named(lines):
    """The files a budget names, once each, in the order they first appear."""
    return list(dict.fromkeys(line.file for line in lines))


def tokens(size):
    """An estimate of the tokens in size bytes: 4 bytes a token, to the nearest."""
    return (size + 2) // 4
