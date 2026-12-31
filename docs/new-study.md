# Start a new study

```mermaid
flowchart TB
  T["Repository name,<br/>used everywhere"] --> Z["Zotero collection<br/>with the same name"]
  Z --> Q["Stage 1:<br/>question and hypotheses"]
  Q --> R["Repository with<br/>the standard layout"]
  R --> S["Entry in sync.json,<br/>then run sync.py"]
  classDef step fill:#DCE8FA,stroke:#2563C9,color:#10233F
  classDef check fill:#D5EFEC,stroke:#0B7A75,color:#0A2E2C
  class T,Z,Q,R step
  class S check
```

1. Choose the name of the repository, such as `Hesitation-in-mouse-perceptual-decisions`. The working copy, the Zotero collection and `sync.json` all use it.
2. Create the Zotero collection with that name, for example in a folder "Papers" that holds one collection per study.
3. Write down the topic, the data that exist, and what is already known or has been seen in them. Then work through [stage 1](stages.md), alone or [with an assistant](assistant.md).
4. Create the repository.
5. Add the study to `sync.json` and run the check.

## Create the repository

```bash
git init -b main ~/Papers/REPOSITORY && cd ~/Papers/REPOSITORY
mkdir -p notes/study/phase1 notes/study/figures notebooks results/data results/analysis datasets environment
printf 'presentation/\n__pycache__/\n' > .gitignore
```

Write the README, the licence, `CITATION.cff` and the pages of stage 1, then commit and publish privately:

```bash
git add -A && git commit -m "Question, hypotheses and layout"
gh repo create REPOSITORY --private --source . --push
```

It becomes public after the licence of every source has been checked (stage 2):

```bash
gh repo edit --visibility public --accept-visibility-change-consequences
```

## Add it to the check

```json
"NAME": {
  "title": "SHORT TITLE",
  "folder": "~/Papers/REPOSITORY",
  "zotero": "REPOSITORY",
  "osf": "",
  "handoff": "~/Papers/Tools/HANDOFF-NAME.md"
}
```

`NAME` and `SHORT TITLE` are only labels for the report. At registration, the OSF id goes into `osf`, and the frozen tag with its commit into `tags`. A software project has only `title`, `folder` and `handoff`.
