# The repository of a study

| Path | Content |
| --- | --- |
| `README.md` | question, phases and their status, results, layout, how to reproduce, citation, licence |
| `notes/study/00_home.md`, `phaseN/` | study pages, one folder per phase; see [study pages](study-pages.md) |
| `notes/study/figures/`, `registration/` | schematic figures with their script; answers for the registration form |
| `notebooks/NN_name.ipynb` | numbered in running order across all phases |
| `notebooks/phaseN_lib.py` | code used by more than one notebook of a phase |
| `results/data/`, `results/analysis/synthetic/`, `results/analysis/real/` | outputs; simulated and real runs never share a folder |
| `datasets/MANIFEST.sha256` | checksums of the data; the data themselves are not tracked |
| `environment/` | requirements and a lock file with exact versions |
| `references.bib` | every cited work, with DOI; written from the study's Zotero collection, never edited by hand |
| `dissemination/` | talks, posters and abstracts, one folder per event |
| `presentation/` | **not tracked** (in `.gitignore`): slides and notes for talks and meetings |
| `LICENSE`, `CITATION.cff` | licence and citation metadata |

A new study starts with these paths. An existing one moves towards them in the steps below.

## What never changes

- Real mode stays locked in the code until the registration link is present.
- A freeze or registration tag is never moved, and registered history is never force-pushed, because the registration cites those commits.
- Pages that were registered stay as registered. Later information goes on a new page.
- Changes to a registered study are recorded with date, reason, and whether the results had been seen, and are submitted as an update to the registration.

One exception exists: data that may not be public. Then a private mirror keeps the full history, only those files are removed, the repository records the original commit (`git cat-file commit`) and file list (`git ls-tree -r`), which reproduce the registered hash, and an update to the registration discloses the change.

## Before the first push

- Check the licence of every source. Data that must be requested from its owner, and values per item derived from it, are never tracked.
- Register in OSF Registries directly. [OSF Projects become read-only after 19 February 2027](https://www.cos.io/osf-changes), so nothing in a study depends on one.

## Move an existing repository to this layout

1. Run `scripts/check_repo.py` and compare the repository with the table.
2. List what is fixed: registered pages, frozen files, tags, and addresses that outside pages load. Search for `raw.githubusercontent.com` and links to `main`.
3. Write the moves as a table of old path, new path and reason.
4. Move with `git mv` in a commit of its own, without editing the text of the files, so that history follows them. Update links in the same commit.
5. If an outside page loads a figure from an old address, leave that figure there with a one-line README.
6. Check that all relative links resolve.
