#!/usr/bin/env python3
"""Check a study repository against the standard layout. Reads only; needs git and Python 3.9+.

python3 check_repo.py PATH                     exit code 1 if anything fails
python3 check_repo.py PATH --forbid PATTERN    also report a name that must not appear
python3 check_repo.py --self-test
"""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile

REQUIRED = [
    "README.md",
    "LICENSE",
    "CITATION.cff",
    "environment",
    "notebooks",
    "results",
    "notes/study/00_home.md",
    "datasets/MANIFEST.sha256",
]
MAX_MB = 10
# phrases written for the author of the study instead of its reader; the list is only a sample
TALK = re.compile(
    r"how to report|to say when|requested (?:by|after)|in response to a review"
    r"|for the (?:slides|abstract|write-up)"
    r"|reading the (?:output|figure)|\bread it as\b|nothing here|typed by hand|quick fix"
    r"|\bso you can\b"
    r"|as (?:you )?(?:requested|discussed)|results in words|tell the same story"
    r"|if something goes wrong"
    r"|the files are correct|what it gives us|can we \w+",
    re.I,
)


def git(repo, *args, ok=(0,)):
    """Return the output of a git command; stop on an exit code that is not expected."""
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, errors="replace")
    if r.returncode not in ok:
        raise SystemExit(f"git {args[0]} failed: {r.stderr.strip()}")
    return r.stdout


def check(repo, forbidden=None):
    """Return all findings as pairs of level (FAIL, WARN or INFO) and text."""
    out = []
    files = [f for f in git(repo, "ls-files", "-z").split("\0") if f]

    def add(level, text):
        """Add one finding."""
        out.append((level, text))

    def path(name):
        """Return the full path of a tracked file."""
        return os.path.join(repo, name)

    for p in REQUIRED:
        if not any(f == p or f.startswith(p + "/") for f in files):
            add("FAIL", f"missing: {p}")
    if not any("lock" in os.path.basename(f) for f in files if f.startswith("environment/")):
        add("WARN", "environment/ has no lock file with exact versions")
    if "references.bib" not in files:
        add("WARN", "no references.bib")

    # git log does not show committers by default, so a wrong one is easy to miss
    if forbidden:
        check_forbidden(repo, forbidden, add)
    people = {p for p in git(repo, "log", "--all", "--format=%an <%ae>%n%cn <%ce>").splitlines()}
    add("INFO", "authors and committers: " + "; ".join(sorted(people)))

    # images, slides and PDFs can carry an embedded origin record (C2PA); figures come from scripts
    for f in files:
        if re.search(r"\.(png|jpe?g|webp|pdf|pptx|docx)$", f, re.I) and os.path.isfile(path(f)):
            if b"c2pa" in open(path(f), "rb").read().lower():
                add("FAIL", f"origin record inside {f}: replace it with an export from its source")

    frozen = (
        re.findall(r'"([^"]+\.(?:ipynb|py))"', open(path("ruff.toml")).read())
        if "ruff.toml" in files
        else []
    )
    for f in files:
        if f.endswith((".ipynb", ".py")) and f not in frozen:
            check_code(path(f), f, add)
        if (
            f.startswith(("datasets/", "models/"))
            and "MANIFEST" not in f
            and not f.endswith((".md", ".gitkeep"))
        ):
            add("FAIL", f"data or weights tracked: {f}")
        if os.path.isfile(path(f)) and os.path.getsize(path(f)) > MAX_MB * 1e6:
            add("WARN", f"larger than {MAX_MB} MB: {f}")
        if f.endswith(".ipynb"):
            check_notebook(path(f), f, add)
        if f.endswith(".md"):
            text = open(path(f), encoding="utf-8").read()
            check_reader(text, f, add)
            for link in re.findall(r"\]\(<?([^)>\s]+)", text):
                target = link.split("#")[0]
                if (
                    target
                    and not re.match(r"[a-z]+:", target)
                    and not os.path.exists(
                        os.path.normpath(os.path.join(os.path.dirname(path(f)), target))
                    )
                ):
                    add("FAIL", f"broken link in {f}: {link}")
    return out


def check_forbidden(repo, pattern, add):
    """Report commits and files that contain a name which must not appear."""
    log = git(repo, "log", "--all", "--format=%h%x09%an <%ae>%x09%cn <%ce>%x09%s %b%x00")
    for line in log.split("\0"):
        if re.search(pattern, line, re.I):
            add("FAIL", f"forbidden name in commit {line.strip().split(chr(9))[0]}")
    # -I skips binary files; a match in a text can be legitimate, so it is a warning
    for line in git(repo, "grep", "-InoiE", pattern, ok=(0, 1)).splitlines():
        add("WARN", f"forbidden name in {line}")


def check_code(full, name, add):
    """Report crowded lines, long lines and functions without a docstring."""
    text = open(full, encoding="utf-8").read()
    if name.endswith(".ipynb"):
        blocks = [
            "".join(c["source"]) for c in json.loads(text)["cells"] if c["cell_type"] == "code"
        ]
    else:
        blocks = [text]
    crowded = long = bare = 0
    for block in blocks:
        block = re.sub(r"^[%!][A-Za-z].*", "pass", block, flags=re.M)  # notebook commands
        long += sum(len(line) > 100 for line in block.splitlines())
        try:
            nodes = list(ast.walk(ast.parse(block)))
        except SyntaxError:
            add("FAIL", f"code does not parse: {name}")
            continue
        bare += sum(isinstance(n, ast.FunctionDef) and ast.get_docstring(n) is None for n in nodes)
        for n in nodes:
            lines = [s.lineno for s in n.body] if isinstance(getattr(n, "body", None), list) else []
            crowded += len(lines) - len(set(lines))
    if crowded or long or bare:
        add(
            "WARN",
            f"readability of {name}: {crowded} statements share a line, "
            f"{long} lines over 100 characters, "
            f"{bare} functions without a docstring",
        )


def check_reader(text, name, add):
    """Report phrases that are written for the author instead of the reader."""
    for match in TALK.finditer(text):
        around = " ".join(text[max(0, match.start() - 30) : match.end() + 30].split())
        add("WARN", f"written for the author, not the reader: {name}: ...{around}...")


def check_notebook(full, name, add):
    """Report saved errors, mixed run order, home folders and text that contradicts the mode."""
    nb = json.load(open(full, encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    outputs = [o for c in code for o in c.get("outputs", [])]
    if any(o.get("output_type") == "error" for o in outputs):
        add("FAIL", f"saved error in {name}")
    counts = [c["execution_count"] for c in code if c.get("execution_count")]
    if counts and counts != list(range(1, len(counts) + 1)):
        add("WARN", f"not run from a fresh kernel: {name} (counts {counts[0]} to {counts[-1]})")
    if re.search(r"/(home|Users)/\w+", json.dumps(outputs)):
        add("WARN", f"home folder path in the outputs of {name}")
    source = "\n".join("".join(c["source"]) for c in code)
    text = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "markdown")
    check_reader(text + "\n" + "\n".join(re.findall(r"title\(.*", source)), name, add)
    if re.search(r'^MODE\s*=\s*"real"', source, re.M) and re.search(
        r'"synthetic"`? \(default', text
    ):
        add("WARN", f"text says synthetic is the default, but the file is set to real: {name}")


def self_test():
    """Check the findings on a small repository with known faults."""
    with tempfile.TemporaryDirectory() as d:
        git(d, "init", "-q")
        who = ["-c", "user.name=A", "-c", "user.email=a@b.c"]
        os.makedirs(d + "/datasets")
        open(d + "/README.md", "w").write("[x](gone.md) [y](README.md)\n## How to report this\n")
        open(d + "/datasets/raw.csv", "w").write("1")
        open(d + "/poster.png", "wb").write(b"\x89PNG c2pa.claim")
        open(d + "/a.py", "w").write("x = 1; y = 2\ndef f():\n    return x\n")
        git(d, "add", "-A")
        git(d, *who, "commit", "-qm", "first")
        found = " | ".join(t for _, t in check(d))
        assert "broken link in README.md: gone.md" in found and "tracked: datasets/raw.csv" in found
        assert "not the reader: README.md" in found and "inside poster.png" in found
        assert "a.py: 1 statements share a line, 0 lines over 100 characters, 1 functions" in found
        assert "missing: LICENSE" in found and "forbidden" not in found
        git(
            d,
            "-c",
            "user.name=Wrong Name",
            "-c",
            "user.email=x@y.z",
            "commit",
            "-q",
            "--allow-empty",
            "--author=A <a@b.c>",
            "-m",
            "second",
        )
        assert any(level == "FAIL" and "in commit" in t for level, t in check(d, "wrong name"))
    print("self-test passed")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 4) or (len(sys.argv) == 4 and sys.argv[2] != "--forbid"):
        raise SystemExit(__doc__)
    if sys.argv[1] == "--self-test":
        self_test()
    else:
        results = check(sys.argv[1], sys.argv[3] if len(sys.argv) == 4 else None)
        for level, text in sorted(results, key=lambda r: ("FAIL", "WARN", "INFO").index(r[0])):
            print(f"{level}  {text}")
        n = sum(level == "FAIL" for level, _ in results)
        print(f"{n} failed")
        raise SystemExit(bool(n))
