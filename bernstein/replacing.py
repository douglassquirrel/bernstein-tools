"""Putting files in a project's folder without ever losing what is there."""

import os


def free(path):
    """path where nothing is there yet, else path-2, path-3 and so on: the first that is free."""
    found, n = path, 1
    while os.path.lexists(found):
        n += 1
        found = f"{path}-{n}"
    return found
