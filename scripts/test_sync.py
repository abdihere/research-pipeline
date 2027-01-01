#!/usr/bin/env python3
"""Check sync.py on a made-up study with stand-ins for GitHub, Zotero and OSF.

python3 test_sync.py        every line starts with "pass"; needs no network
"""

import gzip
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "sync.py"
KEY = "SECRET"
PHRASE = "text of the last update"
REFERENCES = """% first version, written by hand

@article{keles2021,
  author = {Keles, Umit and Lin, Chujun},
  title = {A {Cautionary} Note},
  year = {2021},
  doi = {10.1000/abc}
}

@book{king2009, author = {King, Davis}, title = {Machine Learning}, year = {2009}}

@misc{abdi2026, author = {Abdi, A.}, title = {Plan}, howpublished = {OSF Registries}, year = {2026}}
"""
ZOTERO_ENTRIES = [
    "@article{keles_cautionary_2021,\n\tauthor = {Keles, Umit and Lin, Chujun},\n"
    "\ttitle = {A {Cautionary} Note},\n\tyear = {2021},\n\tdoi = {10.1000/ABC},\n"
    "\tabstract = {One, {two}, three},\n\tfile = {/home/someone/a.pdf},\n}",
    "@book{king_machine_2009,\n\tauthor = {King, Davis},\n\ttitle = {Machine Learning},\n"
    "\tyear = {2009},\n}",
    "@misc{abdi_plan_2026,\n\tauthor = {Abdi, A.},\n\ttitle = {Plan},\n\tyear = {2026},\n"
    "\tnote = {PMID: 1\nPublished: OSF Registries},\n}",
]
NEW_ENTRY = (
    '@article{x,\n\tauthor = {M{\\"u}ller, A.},\n\ttitle = {New Work},\n'
    "\tyear = {2026},\n\tdoi = {10.1000/new},\n}"
)
state = {
    "entries": ZOTERO_ENTRIES,
    "phrase": PHRASE,
    "withdrawn": False,
    "write": False,
    "slow": 0,  # how many of the next requests for entries get no answer in time
}


class StandIn(http.server.BaseHTTPRequestHandler):
    """Answers like the parts of the Zotero and OSF interfaces that sync.py uses."""

    def log_message(self, *arguments):
        """Print nothing."""

    def do_GET(self):
        """Send the answer that fits the address."""
        address = urllib.parse.urlparse(self.path)
        is_zotero = address.path.startswith(("/users", "/keys"))
        if is_zotero and self.headers.get("Zotero-API-Key") != KEY:
            return self.reply(403, {})
        if address.path == "/keys/current":
            access = {"user": {"library": True, "write": state["write"]}}
            return self.reply(200, {"userID": 7, "username": "me", "access": access})
        if address.path.endswith("/collections"):
            return self.reply(200, [{"key": "C1", "data": {"name": "Study"}}])
        if address.path.endswith("/items/top"):
            if state["slow"]:
                state["slow"] -= 1
                time.sleep(3)
                return None
            items = [{"data": {"itemType": "book"}, "bibtex": entry} for entry in state["entries"]]
            items += [{"data": {"itemType": "note"}}] * 7
            asked = urllib.parse.parse_qs(address.query)
            start = int(asked["start"][0])
            return self.reply(200, items[start : start + int(asked["limit"][0])])
        if address.path == "/registrations/abcde/":
            attributes = {"withdrawn": state["withdrawn"]}
            return self.reply(200, {"data": {"attributes": attributes}})
        if address.path == "/registrations/abcde/schema_responses/":
            return self.reply(200, {"data": [{"revision_justification": state["phrase"]}]})
        return self.reply(404, {})

    def reply(self, code, content):
        """Send a status code and content as JSON."""
        self.send_response(code)
        self.send_header("Content-Encoding", "gzip")
        self.end_headers()
        self.wfile.write(gzip.compress(json.dumps(content).encode()))


class Study:
    """A made-up study in a temporary folder, with its own copy of sync.py."""

    def __init__(self, folder, address):
        """Create the study, a stand-in for GitHub, one frozen tag and the settings."""
        self.folder = folder
        self.repo = folder / "study"
        self.tool = folder / "sync"
        self.bib = self.repo / "references.bib"
        self.address = address
        self.tool.mkdir()
        shutil.copy(SCRIPT, self.tool)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", folder / "github"], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", self.repo], check=True)
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.org")
        self.git("remote", "add", "origin", str(folder / "github"))
        (self.repo / "README.md").write_text("study\n")
        self.git("add", ".")
        self.git("commit", "-qm", "first")
        self.bib.write_text(REFERENCES)
        self.git("add", ".")
        self.git("commit", "-qm", "references")
        self.git("tag", "frozen")
        self.git("push", "-q", "origin", "main", "frozen")
        self.frozen = self.git("rev-parse", "--short", "HEAD")
        self.configure()
        self.write_handoff()

    def git(self, *arguments):
        """Return the output of a git command in the study."""
        command = ["git", "-C", str(self.repo), *arguments]
        return subprocess.run(command, check=True, capture_output=True, text=True).stdout.strip()

    def configure(self, **changes):
        """Write sync.json, with changes to the usual entry."""
        entry = {
            "title": "Study",
            "folder": str(self.repo),
            "tags": {"frozen": self.frozen},
            "zotero": "Study",
            "osf": "abcde",
            "osf_text": [PHRASE],
            "handoff": str(self.folder / "HANDOFF.md"),
        }
        entry.update(changes)
        (self.tool / "sync.json").write_text(json.dumps({"projects": {"study": entry}}))

    def write_handoff(self):
        """Write a handoff that names the current commit."""
        commit = self.git("rev-parse", "--short", "HEAD")
        (self.folder / "HANDOFF.md").write_text(f"State of GitHub `main`: {commit} (today)\n")

    def run(self, *arguments, typed=None):
        """Return everything that sync.py prints; the key must never be part of it."""
        result = subprocess.run(
            [sys.executable, str(self.tool / "sync.py"), *arguments],
            capture_output=True,
            text=True,
            input=typed,
            start_new_session=True,
            env={
                **os.environ,
                "SYNC_ZOTERO": self.address,
                "SYNC_OSF": self.address,
                "SYNC_TIMEOUT": "1",
            },
        )
        assert KEY not in result.stdout + result.stderr
        return result.stdout + result.stderr


def expect(name, output, *texts):
    """Print whether the output contains all texts; stop when it does not."""
    missing = [text for text in texts if text not in output]
    print("FAIL" if missing else "pass", name)
    if missing:
        sys.exit(f"missing: {missing}\n{output}")


def test_key(study):
    """A key is asked for, refused when it can write, and stored for the owner only."""
    expect("no key yet", study.run(), "no Zotero key yet")
    state["write"] = True
    expect("a key that can write is refused", study.run("setup", typed=KEY + "\n"), "read access")
    assert not (study.tool / "zotero-key").exists()
    state["write"] = False
    expect("the key is stored", study.run("setup", typed=KEY + "\n"), "Collections: Study")
    assert (study.tool / "zotero-key").stat().st_mode & 0o777 == 0o600


def test_references(study):
    """references.bib is written from Zotero, keeps its keys and never loses an entry."""
    expect("details differ at first", study.run(), "differs from Zotero in some details")
    study.bib.rename(study.folder / "kept.bib")
    expect("no file yet", study.run(), "no references.bib yet; Zotero has 3 works")
    (study.folder / "kept.bib").rename(study.bib)
    written = study.run("references", "study")
    expect("references are written", written, "0 changes of content", "3 references written")
    text = study.bib.read_text()
    assert "@article{keles2021," in text and "@book{king2009," in text
    assert "abstract" not in text and "/home/someone" not in text and "PMID" not in text
    assert "howpublished = {OSF Registries}" in text
    expect("an uncommitted file", study.run(), "1 uncommitted", "same as references.bib")
    study.git("commit", "-qam", "references from Zotero")
    expect("a commit that is not pushed", study.run(), "1 commits not pushed")
    study.git("push", "-q", "origin", "main")
    expect("an old handoff", study.run(), "1 commits newer than the handoff", "1 to do")
    study.write_handoff()
    expect("everything in sync", study.run(), "All in sync")

    state["entries"] = [*ZOTERO_ENTRIES, NEW_ENTRY]
    expect("a new reference in Zotero", study.run(), "lacks 1: New Work")
    study.run("references", "study")
    assert "@article{muller2026," in study.bib.read_text()
    study.git("checkout", "-q", "references.bib")
    state["entries"] = [*ZOTERO_ENTRIES, ZOTERO_ENTRIES[0]]
    expect("a duplicate in Zotero", study.run(), "more than once: A Cautionary Note")
    written = study.run("references", "study")
    expect("a duplicate is not written", written, "Not written", "A Cautionary Note")
    state["entries"] = [ZOTERO_ENTRIES[0].replace("2021}", "2022}"), *ZOTERO_ENTRIES[1:]]
    written = study.run("references", "study")
    expect("a changed year is shown", written, "keles2021, year: 2021 -> 2022")
    study.git("checkout", "-q", "references.bib")
    state["entries"] = ZOTERO_ENTRIES[1:]
    expect("a reference missing in Zotero", study.run(), "1 missing: keles2021")
    expect("nothing is lost", study.run("references", "study"), "Not written", "keles2021")
    assert study.git("status", "--porcelain") == ""
    state["entries"] = ZOTERO_ENTRIES


def test_slow_service(study):
    """A slow answer is asked for again; a service that stays silent does not stop the check."""
    state["slow"] = 1
    expect("a slow answer", study.run(), "All in sync")
    state["slow"] = 3
    silent = study.run()
    expect("a silent service", silent, "did not answer", "osf.io/abcde is public", "1 to do")
    assert "Traceback" not in silent and state["slow"] == 0


def test_registration(study):
    """The registration is public, not withdrawn, and shows its last update."""
    state["phrase"] = ""
    expect("an update that is not public", study.run(), "not public yet")
    state["phrase"] = PHRASE
    state["withdrawn"] = True
    expect("a withdrawn registration", study.run(), "is withdrawn")
    state["withdrawn"] = False
    study.configure(osf="zzzzz")
    expect("an unknown registration", study.run(), "answers 404")
    study.configure(osf="")
    expect("a study that is not registered", study.run(), "not registered yet")
    study.configure()


def test_git(study):
    """Moved tags, missing pulls and unlisted repositories are reported."""
    study.git("tag", "-f", "frozen", "HEAD")
    expect("a moved tag", study.run(), "tag frozen is not at")
    study.git("tag", "-f", "frozen", study.frozen)
    study.git("reset", "-q", "--hard", "HEAD~1")
    expect("a working copy behind GitHub", study.run(), "1 commits behind GitHub")
    other = study.folder / "other"
    subprocess.run(["git", "init", "-q", other], check=True)
    remote = "https://user:TOKEN@github.com/a/b.git"
    subprocess.run(["git", "-C", other, "remote", "add", "origin", remote], check=True)
    listed = study.run("find", str(study.folder))
    expect("an unlisted repository", listed, str(other), "https://github.com/a/b.git")
    assert "TOKEN" not in listed and str(study.repo) not in listed
    expect("a wrong command", study.run("nonsense"), "Projects: study")


def main():
    """Run all tests in a temporary folder."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), StandIn)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory() as folder:
        study = Study(Path(folder), f"http://127.0.0.1:{server.server_port}")
        test_key(study)
        test_references(study)
        test_slow_service(study)
        test_registration(study)
        test_git(study)
    print("all passed")


if __name__ == "__main__":
    main()
