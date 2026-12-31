#!/usr/bin/env python3
"""Check the pages of this repository: links, named files, figures and stage names."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def page_problems(page):
    """Return the broken links, missing files and unclosed blocks of one page."""
    text = page.read_text(encoding="utf-8")
    problems = []
    for target in re.findall(r"\]\((?!https?:)([^)#]+)", text):
        if not (page.parent / target).exists():
            problems.append(f"{page.name}: link to missing {target}")
    for target in re.findall(r"`((?:docs|scripts|templates)/[\w./-]+\.\w+)`", text):
        if not (ROOT / target).exists():
            problems.append(f"{page.name}: names missing {target}")
    if text.count("```") % 2:
        problems.append(f"{page.name}: a code block or figure is not closed")
    return problems


def main():
    """Print every problem and return their number."""
    readme = ROOT / "README.md"
    stages = ROOT / "docs/stages.md"
    problems = []
    for page in [readme, ROOT / "SKILL.md", *sorted((ROOT / "docs").glob("*.md"))]:
        problems += page_problems(page)
    in_figure = re.findall(r'S\d+\["(\d+) ([\w -]+)"\]', readme.read_text(encoding="utf-8"))
    in_pages = re.findall(r"^## (\d+)\. ([\w -]+)$", stages.read_text(encoding="utf-8"), re.M)
    if in_figure != in_pages:
        problems.append("the stages in the README figure differ from docs/stages.md")
    print("\n".join([*problems, f"{len(problems)} problems"]))
    return len(problems)


if __name__ == "__main__":
    raise SystemExit(bool(main()))
