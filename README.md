# Research pipeline

This is how I plan, register, run and publish computational studies: ten stages with a condition between each, one layout for every repository, and a few scripts that check both.

The repository is also a skill. An AI assistant that reads [`SKILL.md`](SKILL.md) follows the same pages, prepares changes as patches and leaves every decision, run and publication to the researcher. [Work with an assistant](docs/assistant.md)

## The ten stages

```mermaid
flowchart TB
  S1["1 Question"] -->|"each hypothesis<br/>can fail"| S2["2 Data"]
  S2 -->|"checks pass,<br/>sharing terms known"| S3["3 Plan"]
  S3 -->|"zero and direction<br/>have a meaning"| S4["4 Simulation"]
  S4 -->|"effects found,<br/>few false positives,<br/>new seeds confirm"| S5["5 Freeze"]
  S5 -->|"a fresh clone<br/>passes the check"| S6["6 Registration"]
  S6 -->|"the link<br/>is in the code"| S7["7 Real run"]
  S7 -->|"outputs committed"| S8["8 Added analyses"]
  S8 -->|"labelled<br/>unregistered"| S9["9 Write-up"]
  S9 -->|"every number<br/>has a source"| S10["10 Release"]
  S4 -. "not passed" .-> S3
  classDef open fill:#DCE8FA,stroke:#2563C9,color:#10233F
  classDef lock fill:#2563C9,stroke:#17408A,color:#FFFFFF
  classDef done fill:#D5EFEC,stroke:#0B7A75,color:#0A2E2C
  class S1,S2,S3,S4 open
  class S5,S6 lock
  class S7,S8,S9,S10 done
```

Light blue stages come before any result is seen, dark blue stages lock the plan, and green stages follow registration. Each arrow carries the condition for moving on. The order matters because a choice made after seeing a result can no longer be called confirmatory. [Each stage in detail](docs/stages.md)

## Where everything lives

```mermaid
flowchart TB
  Z["Zotero<br/>references"] -->|"references.bib"| S["Working copy<br/>edits, runs, private data"]
  S -->|"git push"| G["GitHub<br/>code, results, pages"]
  G -->|"tag and commit"| O["OSF<br/>registration"]
  G -->|"latest commit"| H["Handoff<br/>state, decisions, next steps"]
  H -->|"next change"| S
  classDef home fill:#DCE8FA,stroke:#2563C9,color:#10233F
  classDef public fill:#D5EFEC,stroke:#0B7A75,color:#0A2E2C
  class Z,S,H home
  class G,O public
```

Each kind of information has one home, and every copy goes one way. Blue places are private, green ones public. [How they stay in sync](docs/sync.md)

## Pages

| Page | Answers |
| --- | --- |
| [Stages](docs/stages.md) | What happens at each stage, what does it leave behind, and what may still change? |
| [New study](docs/new-study.md) | How does a study start? |
| [Assistant](docs/assistant.md) | How is the skill installed, who does what, and how is AI use declared? |
| [Work session](docs/work-session.md) | What is the routine of a working day, with its commands? |
| [Sync](docs/sync.md) | Where does each kind of information live, and is everything up to date? |
| [Repository](docs/repository.md) | Which files does a study have, and which of them never change? |
| [Study pages](docs/study-pages.md) | Which pages does a study have, and what must each contain? |
| [Code](docs/code.md) | What makes notebooks reproducible and readable? |
| [Audit](docs/audit.md) | What is checked before a freeze and before a manuscript? |
| [Writing](docs/writing.md) | How are pages, figures and references written? |

## Scripts

They need Python 3.9 or later and git, and nothing else unless noted.

| Script | Purpose |
| --- | --- |
| [`check_repo.py`](scripts/check_repo.py) | compares a study repository with the layout and reports broken links, tracked data and unreadable code |
| [`check_references.py`](scripts/check_references.py) | compares every reference with the record of its DOI |
| [`compare_results.py`](scripts/compare_results.py) | after a rerun, tells rounding from real changes |
| [`format_code.py`](scripts/format_code.py) | formats notebooks and proves that only the layout changed (needs ruff) |
| [`sync.py`](scripts/sync.py) | compares the working copy, GitHub, Zotero, OSF and the handoff of every project |
| [`check_docs.py`](scripts/check_docs.py) | checks the links and figures of this repository |

The figures are Mermaid text inside the pages, so they are edited like any sentence.

## Change it for your own studies

Copy or fork the repository and edit the pages. The skill is the repository itself, packed as one file:

```bash
python3 scripts/check_docs.py          # last line: 0 problems
git commit -am "WHAT CHANGED"
git archive --format=zip --prefix=research-study/ -o research-study.skill HEAD
```

## Licence

[MIT](LICENSE). The pages and scripts may be copied and adapted for other studies.
