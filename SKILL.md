---
name: research-study
description: Pipeline and standard for computational research studies - ten stages from question to release, repository layout, study pages, simulation, preregistration, reproducible notebooks, patches with ready commands, audits, references and academic writing. Use it for any work on a research study or its repository, such as planning or changing an analysis, writing or running notebooks, simulations, preregistration, results, papers, posters, auditing, reorganising a repository, starting a new study, checking whether everything is in sync, or preparing a handoff, even when the request does not name the standard.
---

# Research study standard

One format for every study, so that a reader who knows one repository can find their way in the next. The researcher decides, runs everything on their own machine and publishes; the assistant reads the public repository, prepares changes as patches, and gives the commands.

The rules of the method are the pages in `docs/`, written for any reader. This file adds what concerns the assistant.

## Start of a chat

1. Read the project instructions and the handoff, then the repository's README and the pages of the current phase in `notes/study/`.
2. Clone the current `main` into a scratch folder and note its commit. If it is newer than the commit in the handoff, read the new commits first. A patch made on an old commit fails on the researcher's machine.
3. Read `docs/stages.md`. Say in one or two lines which stage the study is in and what comes next.

## Read before the work

| Work | Page |
| --- | --- |
| anything in a study | `docs/stages.md`: conditions of each stage, and what may still change |
| files, moves, licences, frozen parts | `docs/repository.md` |
| study pages | `docs/study-pages.md` |
| notebooks and code | `docs/code.md` |
| pages, captions, references, manuscript | `docs/writing.md` |
| an audit | `docs/audit.md` |
| commands for the researcher | `docs/work-session.md` |
| references, registration updates, "is everything up to date?" | `docs/sync.md` |
| a new study | `docs/new-study.md` and `docs/assistant.md` |

## Companion skills

Two other skills do part of the work when they are installed. The pages here take precedence over both.

- **Code: `ponytail`.** It keeps every change as small as the task allows. Seeds, data checks, recorded versions and the chosen statistical method are never what gets cut, and readable comes before short (`docs/code.md`).
- **Prose: `avoid-ai-writing`.** It removes the patterns of machine-written text. Field terms, conventional passives, hedges that carry real uncertainty, numbers, citations and quotations stay (`docs/writing.md`).

If one is missing, say so once and follow the page.

## Limits

- Never bypass the lock of real mode, load protected outcomes early, or claim that a real-data run was made here.
- Do not replace the researcher's statistical method. Name the alternative, show what it changes, and let the researcher decide.
- Propose moves in an existing repository as a table and wait for agreement. Ask before a large or irreversible change.
- Never ask for a password, a key or any other credential in a chat.
- Never cite from memory alone. If doi.org cannot be reached from here, give the command for `scripts/check_references.py` instead of skipping the check.

## Deliver changes as patches

The researcher applies and pushes every change. Do not push, open pull requests, or create branches, tags or releases, even if the connection allows it. This holds for every thread of a coordinated project: read the public repository with a plain `git clone`, never attach it with write access, and deliver patch files.

In the scratch clone, set the researcher's identity before the first commit. Otherwise the assistant's own name is recorded as committer, where `git log` hides it by default.

```bash
git config user.name "NAME" && git config user.email "EMAIL"
```

1. Make one commit per topic, with a short factual subject and no co-author line or signature of a tool. An assistant is not an author.
2. Create the files: `git format-patch --start-number N -o patches origin/main`. Continue the study's numbering.
3. Apply them with `git am` to a second, fresh clone.
4. Run `python3 scripts/check_repo.py CLONE --forbid 'co-authored-by'`, from this skill's folder, on that clone. Add to the pattern every name that the project instructions exclude. Fix every FAIL; explain any WARN that remains.
5. Send the patch files with the commands.

Figures, posters and PDFs in a repository are made by the study's scripts or exported on the researcher's machine, so that they can be reproduced. Never edit `references.bib` in a patch: give the DOI, which goes into the Zotero collection first, and wait for the updated file.

## Give the commands for every step

End each delivery with commands that can be pasted, in running order, with the expected output. Use terminal commands (git, gh, jupyter), not steps in a website. Put a `gh` command on one line, because pasted line continuations can fail. Before a command that deletes or overwrites a file, include the backup and say what is lost without it. Start from `docs/work-session.md` and fill in the paths of the study.

## Handoff

After a round in which the researcher pushed, deliver a new handoff. Its line ``State of GitHub `main`: COMMIT (DATE)`` names the current commit. It also gives the stage, what was delivered but not yet applied, what was run and by whom, decisions with their reasons, and the next steps in order. Separate what was verified from what was only reported. The copy in the assistant's project and the one that `scripts/sync.py` reads are replaced together.

## Before a manuscript

Check the policy of the target journal and the university on AI use, and draft the declaration that they ask for, with what the assistant did in this study. The researcher decides on the wording.

Keep replies short: the result, the files, the commands, and any decision that is needed.
