#!/usr/bin/env python3
"""Compare each reference that has a DOI with the record its DOI is registered under.

    python3 check_references.py references.bib notes README.md     exit code 1 if anything fails
    python3 check_references.py --self-test

FAIL: the DOI does not resolve, or title, year or authors differ.
WARN: volume, issue or pages differ or are missing.
References without a DOI are listed, not checked. Quotations and the claims that a source is
cited for need a reader. The script only reads. It needs Python 3.9+ and access to doi.org
(Crossref and DataCite records, so journals, PsyArXiv, OSF and Zenodo).
"""

import html
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

DOI = re.compile(r"10\.\d{4,9}/[^\s\"<>{}|\]]+")
APA = re.compile(r"^[\W_]*(?P<authors>[^\W\d_][^()|]*?)\s*\((?P<year>\d{4})[a-z]?(?:,[^)]*)?\)\.\s")


# letters that Unicode does not split into a base letter and an accent
PLAIN_LETTERS = str.maketrans(
    {"ø": "o", "Ø": "o", "ß": "ss", "ł": "l", "Ł": "l", "đ": "d", "ı": "i", "æ": "ae", "œ": "oe"}
)
LATEX_LETTERS = ("ss", "o", "l", "ae", "oe", "i")


def norm(s):
    """Return a text without markup, accents, spaces and case, so that spellings can be compared."""
    s = re.sub(r"<[^>]+>", "", html.unescape(s))
    s = re.sub(r"\\([a-zA-Z]+)\s*", lambda m: m[1] if m[1] in LATEX_LETTERS else "", s)
    s = s.translate(PLAIN_LETTERS)
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9α-ω]", "", s.lower())


def clean_doi(text):
    """Return the first DOI in a text without trailing punctuation, or None."""
    m = DOI.search(text)
    if not m:
        return None
    d = m[0].rstrip(".,;:*_`'")
    while d.endswith(")") and d.count(")") > d.count("("):
        d = d[:-1].rstrip(".,;")
    return d


def entries(path):
    """Yield label, text, year, number of authors or None, and DOI or None of each reference."""
    text = open(path, encoding="utf-8").read()
    if path.endswith(".bib"):
        for block in re.split(r"(?m)^(?=@)", text)[1:]:
            key = re.match(r"@\w+\{\s*([^,\s]+)", block)
            if not key or re.match(r"@(comment|string|preamble)", block, re.I):
                continue
            a = re.search(r"\bauthor\s*=\s*[{\"](.*?)[}\"]\s*,?\s*\n", block, re.S)
            y = re.search(r"\byear\s*=\s*[{\"]?(\d{4})", block)
            names = re.split(r"\s+and\s+", a[1].strip()) if a else []
            count = None if not names or names[-1].strip().lower() == "others" else len(names)
            own = re.search(r"\bdoi\s*=\s*[{\"](.*?)[}\"]\s*,?\s*\n", block, re.I)
            yield key[1], block, y and y[1], count, clean_doi(own[1] if own else block)
        return
    for line in text.splitlines():
        m = APA.match(line)
        if m:
            names = re.findall(r"[^\W\d_][\w'’\- ]*,\s*(?:[^\W\d_]\.[\s\-‐]?)+", m["authors"])
            partial = not names or re.search(r"et al|…|\.\s?\.\s?\.", m["authors"])
            yield (
                f"{m['authors'][:30]} ({m['year']})",
                line,
                m["year"],
                None if partial else len(names),
                clean_doi(line),
            )


def fetch(doi):
    """Return the record of a DOI, or None if it does not exist; try three times."""
    req = urllib.request.Request(
        "https://doi.org/" + urllib.parse.quote(doi, safe="/:;()._-"),
        headers={
            "Accept": "application/vnd.citationstyles.csl+json",
            "User-Agent": "check_references/1.0",
        },
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt == 2:
                raise
        time.sleep(3 * (attempt + 1))


def compare(text, year, count, rec):
    """Return the differences between a reference and its record as pairs of level and text."""
    if rec is None:
        return [("FAIL", "the DOI does not resolve")]
    out, body = [], norm(text)
    title = rec.get("title") or ""
    title = title[0] if isinstance(title, list) and title else title or ""
    if norm(title) not in body:
        out.append(("FAIL", f"title in the record: {title}"))
    years = {
        str(rec[k]["date-parts"][0][0])
        for k in ("issued", "published-print", "published-online", "published")
        if (rec.get(k) or {}).get("date-parts")
        and rec[k]["date-parts"][0]
        and rec[k]["date-parts"][0][0]
    }
    if year and years and year not in years:
        out.append(("FAIL", f"year in the record: {', '.join(sorted(years))}"))
    people = [
        a.get("family") or a.get("literal") or a.get("name") or "" for a in rec.get("author", [])
    ]
    persons = [a for a in rec.get("author", []) if a.get("given")]
    group_first = bool(people) and not rec["author"][0].get("given")
    if count == 1 and group_first:  # cited by the name of the group alone
        people = persons = people[:1]
    missing = []
    for name in people if count else people[:1]:
        if norm(re.sub(r"^The ", "", name)) in body:
            continue
        if norm(name.split()[-1] if name.split() else name) in body:
            out.append(("WARN", f"surname in the record: {name}"))
        else:
            missing.append(name)
    counts = (len(people), len(persons))  # a page reference is counted without its groups
    if missing or (count and people and count not in counts and count < 19):
        out.append(("FAIL", f"authors in the record ({len(people)}): {', '.join(people)}"))
    if count:  # a full reference, not a one-line list entry
        for k in ("volume", "issue", "page"):
            v = str(rec.get(k) or "")
            if v and norm(v) not in body:
                out.append(("WARN", f"{k} in the record: {v}"))
    return out


def files(args):
    """Yield the given files, and the Markdown and BibTeX files of the given folders."""
    for a in args:
        if os.path.isdir(a):
            for d, _, names in os.walk(a):
                yield from (
                    os.path.join(d, n) for n in sorted(names) if n.endswith((".md", ".bib"))
                )
        else:
            yield a


def main(args, get=fetch, pause=0.2):
    """Print every difference and return the number of failures; `get` returns a record."""
    cache, seen, tally, no_doi = {}, set(), {"FAIL": 0, "WARN": 0}, set()
    for path in files(args):
        for label, text, year, count, doi in entries(path):
            if not doi:
                no_doi.add(label)
                continue
            if (doi.lower(), norm(text)) in seen:
                continue
            seen.add((doi.lower(), norm(text)))
            if doi.lower() not in cache:
                try:
                    cache[doi.lower()] = get(doi)
                except Exception as e:
                    if not cache and not isinstance(e, urllib.error.HTTPError):
                        sys.exit(f"doi.org cannot be reached: {e}")
                    cache[doi.lower()] = e
                time.sleep(pause)
            rec = cache[doi.lower()]
            found = (
                [("FAIL", f"not checked, no answer: {rec}")]
                if isinstance(rec, Exception)
                else compare(text, year, count, rec)
            )
            for level, msg in found:
                tally[level] += 1
                print(f"{level}  {os.path.basename(path)}  {label}  {doi}\n      {msg}")
    for label in sorted(no_doi):
        print(f"no DOI  {label}")
    print(
        f"{len(seen)} references with {len(cache)} DOIs: {tally['FAIL']} failed, "
        f"{tally['WARN']} warnings; {len(no_doi)} without a DOI"
    )
    return tally["FAIL"]


def entries_of(folder, text):
    """Return the entries of a BibTeX text (for the self-test)."""
    path = os.path.join(folder, "one.bib")
    with open(path, "w", encoding="utf-8") as file:
        file.write(text)
    return list(entries(path))


def self_test():
    """Check the comparison on made-up references and records."""
    import tempfile

    rec = {
        "title": "On <i>Müller</i> cells: A test",
        "issued": {"date-parts": [[2020, 5]]},
        "volume": "12",
        "page": "1-9",
        "author": [{"family": "Müller"}, {"family": "O'Toole"}],
    }
    two = {**rec, "author": rec["author"] + [{"family": "Zhang"}]}
    with tempfile.TemporaryDirectory() as d:

        def run(name, text, record):
            """Return the result of a run on one text and record."""
            p = os.path.join(d, name)
            open(p, "w", encoding="utf-8").write(text)
            return main([p], get=lambda _: record, pause=0)

        bib = (
            "@article{a,\n  author = {M{\\\"u}ller, A. and O'Toole, B.},\n"
            '  title = {On {M{\\"u}ller} Cells: {A} Test}, volume = {12}, pages = {1--9},\n'
            "  year = {2020},\n  doi = {10.1000/a(1)b}\n}\n"
        )
        apa = (
            "- Müller, A., & O'Toole, B. (2020). On Müller cells: A test. _J, 12_, 1–9. "
            "https://doi.org/10.1000/ab.\n"
        )
        assert run("r.bib", bib, rec) == 0 and run("r.md", apa, rec) == 0
        assert run("r.md", apa, two) == 1 and run("r.bib", bib, two) == 1, (
            "a missing author must fail"
        )
        assert (
            run("r.md", apa.replace("(2020)", "(2019)"), rec) == 1
            and run("r.md", apa.replace("cells", "cell"), rec) == 1
        )
        assert (
            run("r.md", apa.replace(", & O'Toole, B.", ", Zhang, Z., & O'Toole, B."), rec) == 1
        ), "an extra author must fail"
        assert (
            run("r.md", apa, None) == 1
            and run(
                "r.md",
                "| Müller (2020). On Müller cells: A test | [x](https://doi.org/10.1000/ab) |\n",
                two,
            )
            == 0
        )
        group = {
            **rec,
            "author": [
                {"family": "Müller", "given": "A."},
                {"name": "The Test Laboratory"},
                {"family": "Ann O'Toole", "given": "B."},
            ],
        }
        with_group = apa.replace(", & O'Toole", ", Test Laboratory, & O'Toole")
        assert run("r.md", with_group, group) == 0, "a group among the authors is accepted"
        assert run("r.md", apa, group) == 1, "a missing group must fail"
        lab = {**rec, "author": [{"name": "Test Laboratory"}, *group["author"][::2]]}
        alone = bib.replace("M{\\\"u}ller, A. and O'Toole, B.", "{Test Laboratory}")
        assert "{Test Laboratory}" in alone and run("r.bib", alone, lab) == 0
        linked = bib.replace("  doi =", "  url = {https://x.org/10.1000/other/abstract},\n  doi =")
        assert [entry[4] for entry in entries_of(d, linked)] == ["10.1000/a(1)b"]
        assert (
            run("r.md", "Text citing Müller et al. (2020) and 10.1000/ab in a sentence.\n", None)
            == 0
        )
    assert (
        clean_doi("(https://doi.org/10.1016/S0896-6273(02)00963-7).")
        == "10.1016/S0896-6273(02)00963-7"
    )
    print("self-test passed")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif len(sys.argv) < 2:
        sys.exit(__doc__)
    else:
        sys.exit(1 if main(sys.argv[1:]) else 0)
