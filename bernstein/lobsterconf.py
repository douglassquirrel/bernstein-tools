"""What a project's lobster.conf says: KEY=value lines, read and never run."""


def conf_settings(lines):
    """The settings in the lines of a lobster.conf: the last line for a key is the one that counts."""
    found = {}
    for line in lines:
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            found[key.strip()] = value.strip()
    return found


def read_conf_file(path):
    with open(path, encoding="utf-8") as f:
        return conf_settings(f)
