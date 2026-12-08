#!/usr/bin/env python3
"""Detect tracked sibling paths that collide on case-insensitive filesystems.

Two names in the same folder collide when they differ only by letter case
(HoMedics vs Homedics) or by Unicode normalization (precomposed vs decomposed
accents, which macOS treats as the same name).
"""

from collections import defaultdict
import os
import subprocess
import sys
import unicodedata


def fold(name):
    """Return the key a case-insensitive filesystem would compare on.

    Names are normalized to NFC first, so "Café" typed with a precomposed or
    a decomposed accent folds to the same key. Case is then folded one
    character at a time using simple 1:1 mappings only, which is closer to
    what NTFS and APFS do than str.casefold(): casefold() would treat "ß" and
    "ss" as equal, which those filesystems do not.
    """
    name = unicodedata.normalize("NFC", name)
    folded = []
    for char in name:
        lower = char.lower()
        folded.append(lower if len(lower) == 1 else char)
    return "".join(folded)


def find_case_collisions(paths):
    children = defaultdict(set)

    for path in paths:
        if not path:
            continue
        parts = path.split("/")
        for index, name in enumerate(parts):
            parent = "/".join(parts[:index])
            children[parent].add(name)

    collisions = []
    for parent, names in children.items():
        groups = defaultdict(list)
        for name in names:
            groups[fold(name)].append(name)

        for variants in groups.values():
            if len(variants) > 1:
                collisions.append((parent, sorted(variants)))

    return sorted(collisions)


def escape_annotation(value):
    """Escape a value for a GitHub Actions workflow command."""
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def escape_property(value):
    return escape_annotation(value).replace(":", "%3A").replace(",", "%2C")


def main():
    paths = subprocess.check_output(
        ["git", "ls-files", "-z"], text=True
    ).split("\0")
    collisions = find_case_collisions(paths)

    if not collisions:
        print(f"No case-insensitive path collisions found in {len(paths) - 1} tracked paths.")
        return 0

    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"

    print("Case-insensitive path collisions found:", file=sys.stderr)
    for parent, variants in collisions:
        location = parent or "."
        print(f"  {location}: {', '.join(variants)}", file=sys.stderr)

        if in_actions:
            message = (
                f"These names collide on case-insensitive filesystems "
                f"(Windows, macOS): {', '.join(variants)}. Rename one so they "
                f"differ by more than letter case or accent encoding."
            )
            for name in variants:
                full_path = f"{parent}/{name}" if parent else name
                print(
                    f"::error file={escape_property(full_path)},"
                    f"title=Case collision::{escape_annotation(message)}"
                )

    return 1


if __name__ == "__main__":
    sys.exit(main())
