#!/usr/bin/env python3
"""Formats the code of a repository with ruff and proves that only the layout changed.

pip install ruff
python3 format_code.py REPO        uses REPO/ruff.toml; stops at the first difference in meaning
"""

import ast
import json
import re
import subprocess
import sys


def tree(code):
    """Return the syntax tree of a code cell, with notebook commands left out."""
    return ast.dump(ast.parse(re.sub(r"^[%!][A-Za-z].*", "pass", code, flags=re.M)))


def ruff(repo, name):
    """Format one file in place; ruff.toml decides whether it is excluded."""
    subprocess.run(["ruff", "format", "-q", "--force-exclude", name], cwd=repo, check=True)


def format_file(repo, name):
    """Format one notebook or script and return the number of changed code blocks."""
    path = f"{repo}/{name}"
    before = open(path, encoding="utf-8").read()
    ruff(repo, name)
    after = open(path, encoding="utf-8").read()
    if name.endswith(".py"):
        assert tree(before) == tree(after), name
        return int(before != after)
    if before == after:
        return 0
    old, new = json.loads(before), json.loads(after)
    assert len(old["cells"]) == len(new["cells"]), name
    changed = 0
    for a, b in zip(old["cells"], new["cells"]):
        code_a, code_b = "".join(a["source"]), "".join(b["source"])
        if a["cell_type"] != "code":
            assert code_a == code_b, name
            continue
        assert tree(code_a) == tree(code_b), name
        a["source"] = code_b.splitlines(True)  # everything else in the notebook stays as it was
        changed += code_a != code_b
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(old, indent=1, ensure_ascii=False) + "\n")
    return changed


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    repo = sys.argv[1]
    listed = subprocess.run(
        ["git", "ls-files", "*.ipynb", "*.py"], cwd=repo, capture_output=True, text=True, check=True
    )
    for name in listed.stdout.splitlines():
        print(f"{format_file(repo, name):3} blocks reformatted, same code: {name}")
