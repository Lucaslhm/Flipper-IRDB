#!/usr/bin/env python3
"""Detect tracked sibling paths that collide on case-insensitive filesystems."""

from collections import defaultdict
import subprocess
import sys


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
        folded = defaultdict(list)
        for name in names:
            folded[name.casefold()].append(name)

        for variants in folded.values():
            if len(variants) > 1:
                location = parent or "."
                collisions.append((location, sorted(variants)))

    return sorted(collisions)


def main():
    paths = subprocess.check_output(
        ["git", "ls-files", "-z"], text=True
    ).split("\0")
    collisions = find_case_collisions(paths)

    if not collisions:
        print("No case-insensitive path collisions found.")
        return 0

    print("Case-insensitive path collisions found:", file=sys.stderr)
    for parent, variants in collisions:
        print(f"{parent}: {', '.join(variants)}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
