#!/usr/bin/env python3
"""Compare each project's working copy, GitHub, Zotero, OSF and handoff file.

    python3 sync.py                     check all projects; changes nothing
    python3 sync.py check NAME          check one project
    python3 sync.py references NAME     write the project's references.bib from Zotero
    python3 sync.py setup               store a read-only Zotero key (asked without showing it)
    python3 sync.py find FOLDER         list git repositories that are not in sync.json

The projects are listed in sync.json, beside this file. No command commits or pushes.
"""

import getpass
import gzip
import http.client
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "sync.json"
KEY_FILE = HERE / "zotero-key"
ZOTERO = os.environ.get("SYNC_ZOTERO", "https://api.zotero.org")
OSF = os.environ.get("SYNC_OSF", "https://api.osf.io/v2")
TIMEOUT = float(os.environ.get("SYNC_TIMEOUT", "60"))  # seconds without an answer
ATTEMPTS = 3
PAGE = 5  # results per request; some networks cut off replies of more than about 8 KB
LEFT_OUT = {
    "abstract",
    "annote",
    "copyright",
    "file",
    "keywords",
    "langid",
    "language",
    "note",
    "shorttitle",
    "urldate",
}


# ---------------------------------------------------------------- helpers


def git(folder, *arguments):
    """Return (succeeded, output) of a git command run in a folder."""
    result = subprocess.run(["git", "-C", str(folder), *arguments], capture_output=True, text=True)
    return result.returncode == 0, (
        result.stdout if result.returncode == 0 else result.stderr
    ).strip()


def get_json(url, key=None):
    """Return the JSON at an address, asking again when there is no answer.

    The Zotero key travels in a header, never in the address.
    """
    headers = {"User-Agent": "research-sync", "Zotero-API-Version": "3"}
    headers["Accept-Encoding"] = "gzip"
    if key:
        headers["Zotero-API-Key"] = key
    request = urllib.request.Request(url, headers=headers)
    for _ in range(ATTEMPTS):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT) as reply:
                content = reply.read()
                if reply.headers.get("Content-Encoding") == "gzip":
                    content = gzip.decompress(content)
                return json.loads(content)
        except urllib.error.HTTPError:
            raise
        except (OSError, http.client.HTTPException):
            continue
    host = urllib.parse.urlparse(url).netloc
    raise LookupError(f"{host} did not answer {ATTEMPTS} times; run the check again later")


def report(ok, place, text, fix=None):
    """Return one line of the report as a dictionary."""
    return {"ok": ok, "place": place, "text": text, "fix": fix}


# ---------------------------------------------------------------- server and GitHub


def check_git(folder, tags):
    """Compare the working copy with GitHub, and the tags with their recorded commits."""
    if not (folder / ".git").exists():
        return [report(False, "server", f"no git repository at {folder}")]
    fetched, message = git(folder, "fetch", "--quiet", "origin")
    if not fetched:
        return [report(False, "GitHub", "not reachable: " + message.splitlines()[-1])]
    has_main, _ = git(folder, "rev-parse", "--verify", "--quiet", "origin/main")
    branch = "main" if has_main else "master"
    found = []
    changed = git(folder, "status", "--porcelain")[1].splitlines()
    if changed:
        names = ", ".join(line[3:] for line in changed[:3])
        found.append(
            report(
                False,
                "server",
                f"{len(changed)} uncommitted: {names}",
                f"cd {folder} && git status",
            )
        )
    current = git(folder, "rev-parse", "--abbrev-ref", "HEAD")[1]
    if current != branch:
        found.append(
            report(
                False,
                "server",
                f"on branch {current}, not {branch}",
                f"git -C {folder} switch {branch}",
            )
        )
    ahead = git(folder, "rev-list", "--count", f"origin/{branch}..HEAD")[1]
    behind = git(folder, "rev-list", "--count", f"HEAD..origin/{branch}")[1]
    if ahead != "0":
        found.append(
            report(False, "GitHub", f"{ahead} commits not pushed", f"git -C {folder} push")
        )
    if behind != "0":
        found.append(
            report(
                False,
                "server",
                f"{behind} commits behind GitHub",
                f"git -C {folder} pull --ff-only",
            )
        )
    found += check_tags(folder, tags)
    if not found:
        commit = git(folder, "log", "-1", "--format=%h, %cs")[1]
        found.append(report(True, "GitHub", f"same as the working copy ({commit})"))
    return found


def check_tags(folder, tags):
    """Report every recorded tag that points to another commit here or on GitHub."""
    found = []
    listed = git(folder, "ls-remote", "--tags", "origin")[1]
    remote = {}
    for line in listed.splitlines():
        commit, name = line.split("\t")
        name = name.removeprefix("refs/tags/")
        if name.endswith("^{}") or name not in remote:
            remote[name.removesuffix("^{}")] = commit
    for name, expected in tags.items():
        local = git(folder, "rev-parse", "--verify", "--quiet", name + "^{commit}")[1]
        if not local.startswith(expected):
            found.append(report(False, "server", f"tag {name} is not at {expected}"))
        if not remote.get(name, "").startswith(expected):
            found.append(report(False, "GitHub", f"tag {name} is not at {expected}"))
    return found


# ---------------------------------------------------------------- Zotero and references.bib


def plain(text):
    """Return a title, name or DOI without case, accents and markup, so that it can be compared."""
    text = unicodedata.normalize("NFKD", text.strip().lower())
    text = re.sub(r"<[^>]+>|^\W*https?://(dx\.)?doi\.org/", "", text)
    text = re.sub(r"\\(textit|emph|textbf|textsuperscript|textsubscript)\b|\\[^a-z]", "", text)
    return re.sub(r"[^a-z0-9./]", "", text)


def readable(value, length=60):
    """Return a BibTeX value without braces, cut to a length that fits on a line."""
    return re.sub(r"[{}]", "", value).strip()[:length]


def some(texts, limit=5):
    """Return the first texts of a list, and how many more there are."""
    more = f"; and {len(texts) - limit} more" if len(texts) > limit else ""
    return "; ".join(texts[:limit]) + more


def split_entry(entry):
    """Return (type, key, fields) of one BibTeX entry; fields maps a name to its raw value."""
    kind, key, body = re.match(r"\s*@(\w+)\s*\{\s*([^,\s]*)\s*,(.*)\}\s*$", entry, re.S).groups()
    parts, depth, start = [], 0, 0
    for position, letter in enumerate(body):
        if letter in "{}" and body[position - 1] != "\\":
            depth += 1 if letter == "{" else -1
        if letter == "," and depth == 0:
            parts.append(body[start:position])
            start = position + 1
    parts.append(body[start:])
    fields = dict(part.split("=", 1) for part in parts if "=" in part)
    return (
        kind.lower(),
        key,
        {name.strip().lower(): value.strip() for name, value in fields.items()},
    )


def read_bib(path):
    """Return the entries of a .bib file as a list of (type, key, fields)."""
    if not path.exists():
        return []
    text = "\n".join(line for line in path.read_text().splitlines() if not line.startswith("%"))
    return [split_entry(entry) for entry in re.split(r"\n(?=@)", "\n" + text) if entry.strip()]


def identity(fields):
    """Return the DOI of an entry, or its title when it has none."""
    return plain(fields.get("doi", "").strip('{}"')) or plain(fields.get("title", ""))


def public_fields(fields):
    """Return the fields for references.bib, without abstracts, notes and file paths.

    Zotero has no field for howpublished. It keeps the value as a line "Published: ..." in the
    Extra box, which arrives here as a note.
    """
    kept = {name: value for name, value in fields.items() if name not in LEFT_OUT}
    published = re.search(r"Published: ([^\n{}]+)", fields.get("note", ""))
    if published:
        kept["howpublished"] = "{" + published.group(1).strip() + "}"
    return kept


def zotero_entries(collection_name):
    """Return the entries of a Zotero collection."""
    if not KEY_FILE.exists():
        raise LookupError("no Zotero key yet; run: python3 " + str(HERE / "sync.py") + " setup")
    user, key = KEY_FILE.read_text().split()
    library = f"{ZOTERO}/users/{user}"
    matches = [
        item["key"]
        for item in get_all(f"{library}/collections?", key)
        if item["data"]["name"] == collection_name
    ]
    if len(matches) != 1:
        raise LookupError(
            f"{len(matches)} Zotero collections are named “{collection_name}”; one is needed"
        )
    items = get_all(f"{library}/collections/{matches[0]}/items/top?include=data,bibtex&", key)
    entries = []
    for item in items:
        if item["data"]["itemType"] in ("note", "attachment") or not item.get("bibtex", "").strip():
            continue
        kind, name, fields = split_entry(item["bibtex"])
        entries.append((kind, name, public_fields(fields)))
    return entries


def get_all(address, key):
    """Return all results of a Zotero request, asked for in small pages."""
    results = []
    while True:
        page = get_json(f"{address}limit={PAGE}&start={len(results)}", key)
        results += page
        if len(page) < PAGE:
            return results


def new_key(fields, used):
    """Return a key such as keles2021 that is not used yet."""
    author = re.sub(r"[{}\\\"'~^`]", "", fields.get("author", "anon"))
    surname = author.split(" and ")[0].split(",")[0].split(" ")[-1]
    year = re.search(r"\d{4}", fields.get("year", "") + fields.get("date", ""))
    base = re.sub(r"\W", "", surname.lower()) + (year.group() if year else "")
    options = [base] + [base + letter for letter in "abcdefghijklmnopqrstuvwxyz"]
    return next(option for option in options if option not in used)


def bib_text(collection_name, entries, existing):
    """Return the text of references.bib; an entry keeps the key that it already has."""
    keys = {identity(fields): key for _, key, fields in existing}
    used = set(keys.values())
    blocks = []
    for kind, _, fields in entries:
        key = keys.get(identity(fields)) or new_key(fields, used)
        used.add(key)
        lines = ",\n".join(f"  {name} = {value}" for name, value in fields.items())
        blocks.append((key.lower(), f"@{kind}{{{key},\n{lines}\n}}\n"))
    head = f"% Written from the Zotero collection “{collection_name}”. Change references there.\n\n"
    return head + "\n".join(block for _, block in sorted(blocks))


def duplicates(entries):
    """Return the titles of works that are in the collection more than once."""
    seen = [identity(fields) for _, _, fields in entries]
    repeated = {i for i in seen if seen.count(i) > 1}
    titles = {identity(fields): fields.get("title", "") for _, _, fields in entries}
    return [readable(titles[i]) for i in sorted(repeated)]


def content_changes(existing, entries):
    """Return the fields of known works whose content, not only its format, would change."""
    new = {identity(fields): fields for _, _, fields in entries}
    changes = []
    for _, key, fields in existing:
        after = new.get(identity(fields), {})
        for name, value in fields.items():
            if plain(value) != plain(after.get(name, "")):
                changes.append(
                    f"{key}, {name}: {readable(value)} -> {readable(after.get(name, '-'))}"
                )
    return changes


def check_references(name, folder, collection_name):
    """Compare references.bib with the Zotero collection."""
    path = folder / "references.bib"
    existing = read_bib(path)
    try:
        entries = zotero_entries(collection_name)
    except (LookupError, urllib.error.HTTPError) as problem:
        return [report(False, "Zotero", str(problem))]
    write = f"python3 {HERE / 'sync.py'} references {name}"
    place = f"the collection “{collection_name}”"
    in_zotero = {identity(fields): fields.get("title", "") for _, _, fields in entries}
    in_file = {identity(fields): key for _, key, fields in existing}
    only_file = [in_file[i] for i in in_file if i not in in_zotero]
    only_zotero = [readable(in_zotero[i]) for i in in_zotero if i not in in_file]
    found = []
    if duplicates(entries):
        text = "more than once: " + some(duplicates(entries))
        found.append(report(False, "Zotero", text, f"merge them in {place}"))
    if only_file:
        text = f"{len(only_file)} missing: " + some(only_file)
        found.append(report(False, "Zotero", text, f"add them to {place}"))
    if not existing:
        text = f"no references.bib yet; Zotero has {len(in_zotero)} works"
        found.append(report(False, "GitHub", text, write))
    elif only_zotero:
        text = f"references.bib lacks {len(only_zotero)}: " + some(only_zotero)
        found.append(report(False, "GitHub", text, write))
    if not found and path.read_text() != bib_text(collection_name, entries, existing):
        text = "references.bib differs from Zotero in some details"
        found.append(report(False, "GitHub", text, write))
    return found or [report(True, "Zotero", f"{len(entries)} references, same as references.bib")]


def write_references(name, folder, collection_name):
    """Write references.bib from Zotero, unless that would lose or repeat an entry."""
    path = folder / "references.bib"
    existing = read_bib(path)
    entries = zotero_entries(collection_name)
    kept = {identity(fields) for _, _, fields in entries}
    lost = [key for _, key, fields in existing if identity(fields) not in kept]
    if lost:
        sys.exit(
            f"Not written. These entries are not in Zotero: {', '.join(lost)}.\n"
            f"Add them to the collection “{collection_name}”, or delete them from {path}."
        )
    if duplicates(entries):
        sys.exit("Not written. Merge these duplicates in Zotero: " + "; ".join(duplicates(entries)))
    changes = content_changes(existing, entries)
    print(f"{len(changes)} changes of content in entries that were already there")
    print("\n".join(f"  {change}" for change in changes))
    path.write_text(bib_text(collection_name, entries, existing))
    print(f"{len(entries)} references written to {path}. Next:")
    print(f"cd {folder} && git diff --stat && git add references.bib")
    print('git commit -m "References: update from Zotero" && git push')


# ---------------------------------------------------------------- OSF and the handoff


def check_osf(guid, expected_texts):
    """Check that the registration is public, not withdrawn, and that an update gives the expected reason."""
    if not guid:
        return [report(True, "OSF", "not registered yet")]
    try:
        address = f"{OSF}/registrations/{guid}/"
        registration = get_json(address + "?fields[registrations]=withdrawn,pending_withdrawal")
        updates = get_json(
            address + "schema_responses/?fields[schema-responses]=revision_justification"
        )
    except urllib.error.HTTPError as problem:
        return [report(False, "OSF", f"osf.io/{guid} answers {problem.code}")]
    except LookupError as problem:
        return [report(False, "OSF", str(problem))]
    state = registration["data"]["attributes"]
    if state.get("withdrawn") or state.get("pending_withdrawal"):
        return [report(False, "OSF", f"osf.io/{guid} is withdrawn or about to be")]
    shown = json.dumps(updates, ensure_ascii=False)
    missing = [text for text in expected_texts if text not in shown]
    if missing:
        return [report(False, "OSF", "the last update is not public yet: " + "; ".join(missing))]
    return [report(True, "OSF", f"osf.io/{guid} is public and shows the last update")]


def check_handoff(folder, path):
    """Compare the commit named in the handoff with GitHub."""
    if not path.exists():
        return [report(False, "handoff", f"missing at {path}")]
    named = re.search(r"State of GitHub `main`: ([0-9a-f]{7,40})", path.read_text())
    if not named:
        return [report(False, "handoff", "it has no line “State of GitHub `main`: COMMIT”")]
    known, newer = git(folder, "rev-list", "--count", f"{named.group(1)}..origin/main")
    if known and newer == "0":
        return [report(True, "handoff", f"describes the latest commit ({named.group(1)})")]
    text = f"{newer} commits newer than the handoff" if known else "it names an unknown commit"
    return [report(False, "handoff", text, f"update {path}")]


# ---------------------------------------------------------------- commands


def check(name, project):
    """Print the state of one project and return the number of things to do."""
    folder = Path(project["folder"]).expanduser()
    print(f"\n== {project.get('title', name)}")
    found = check_git(folder, project.get("tags", {}))
    if "zotero" in project and folder.exists():
        found += check_references(name, folder, project["zotero"])
    if "osf" in project:
        found += check_osf(project["osf"], project.get("osf_text", []))
    if "handoff" in project and folder.exists():
        found += check_handoff(folder, Path(project["handoff"]).expanduser())
    for line in found:
        print(f"  {'ok  ' if line['ok'] else 'TODO'}  {line['place']:<7} {line['text']}")
        if line["fix"]:
            print(f"                -> {line['fix']}")
    return sum(not line["ok"] for line in found)


def setup():
    """Ask for a Zotero key, refuse one that can write, and store it for this user only."""
    key = getpass.getpass("Zotero key (not shown while you paste): ").strip()
    try:
        owner = get_json(f"{ZOTERO}/keys/current", key)
    except urllib.error.HTTPError as problem:
        sys.exit(f"Zotero refused the key ({problem.code}).")
    if owner.get("access", {}).get("user", {}).get("write"):
        sys.exit("This key can change your library. Create one with read access only.")
    with open(os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as file:
        file.write(f"{owner['userID']}\n{key}\n")
    KEY_FILE.chmod(0o600)
    names = [
        item["data"]["name"]
        for item in get_all(f"{ZOTERO}/users/{owner['userID']}/collections?", key)
    ]
    user = owner.get("username", owner["userID"])
    print(f"Stored for {user}. Collections: {', '.join(names) or 'none'}")


def find(start, projects):
    """List git repositories below a folder that are not in sync.json."""
    known = {Path(project["folder"]).expanduser().resolve() for project in projects.values()}
    for parent, folders, _ in os.walk(Path(start).expanduser()):
        depth = len(Path(parent).relative_to(Path(start).expanduser()).parts)
        if ".git" in folders and Path(parent).resolve() not in known:
            has_address, address = git(parent, "remote", "get-url", "origin")
            address = re.sub("//[^/@]*@", "//", address) if has_address else "no GitHub address"
            changed = len(git(parent, "status", "--porcelain")[1].splitlines())
            print(f"{parent}  |  {address}  |  {changed} uncommitted")
        folders[:] = [
            f
            for f in folders
            if depth < 3 and not f.startswith(".") and f not in ("snap", "node_modules")
        ]


def main():
    """Read the command and run it."""
    command, *rest = sys.argv[1:] or ["check"]
    projects = json.loads(CONFIG.read_text())["projects"]
    if command == "setup":
        setup()
    elif command == "find" and rest:
        find(rest[0], projects)
    elif command == "references" and rest and "zotero" in projects.get(rest[0], {}):
        project = projects[rest[0]]
        write_references(rest[0], Path(project["folder"]).expanduser(), project["zotero"])
    elif command == "check" and all(name in projects for name in rest):
        open_points = sum(check(name, projects[name]) for name in rest or projects)
        print(f"\n{open_points} to do" if open_points else "\nAll in sync")
    else:
        sys.exit(__doc__ + f"\nProjects: {', '.join(projects)}")


if __name__ == "__main__":
    try:
        main()
    except (LookupError, urllib.error.HTTPError) as problem:
        sys.exit(f"Stopped: {problem}")
