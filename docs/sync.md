# Keep everything in sync

Each kind of information has one home. The other places hold a copy or a link, and every copy goes one way.

| Place | Home of | Direction |
| --- | --- | --- |
| Working copy | edits, runs, licensed data, `presentation/` | pull before work, push after |
| GitHub | code, results, study pages | the public version of the working copy |
| Zotero | references, one collection per study, named like its repository | `sync.py references NAME` writes `references.bib`, which is then committed |
| OSF | the registration | frozen; it cites the tag and commit, and changes only by a registered update |
| Handoff | state, decisions, next steps | one private page per study that names the latest commit; the copy in an assistant's project is replaced together with it |

Software projects use the same setup without Zotero and OSF.

## The check

```bash
python3 ~/Papers/Tools/sync/sync.py                     # all projects; last line: All in sync
python3 ~/Papers/Tools/sync/sync.py references NAME     # Zotero to references.bib
python3 ~/Papers/Tools/sync/sync.py find ~              # repositories that are not listed yet
```

The check lists what is out of date, with the command that fixes it. It fetches from GitHub and otherwise changes nothing.

## Install

```bash
mkdir -p ~/Papers/Tools/sync
cp ~/Papers/research-pipeline/scripts/sync.py ~/Papers/Tools/sync/
cp ~/Papers/research-pipeline/templates/sync.json ~/Papers/Tools/sync/
python3 ~/Papers/Tools/sync/sync.py setup
```

`sync.json` lists the projects. `setup` asks for a Zotero key and refuses one that can change the library. The key is stored beside the script, readable by its owner only. An update of the script needs only the second line, because `sync.json` and the key stay where they are.

## Rules

- **References** are never edited in `references.bib`. A new work goes into the Zotero collection first. Entries are matched by DOI, or by title when there is no DOI, so their keys stay the same.
- **The handoff** contains the line ``State of GitHub `main`: COMMIT (DATE)``, which the check reads.
- **An update of a registration** gets a phrase from its stated reason in `osf_text`, one that no earlier update contains. The check then shows whether the update is public.
- **Tags** that a registration or release cites are listed in `sync.json` with their commits.

After a change to `sync.py`, run `python3 scripts/test_sync.py`.
