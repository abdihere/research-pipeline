# Work with an AI assistant

```mermaid
flowchart TB
  A["Describe the change"] --> B["Read the pages and the<br/>latest public commit"]
  B --> C["Write a patch and test it<br/>on a fresh clone"]
  C --> D["Review and apply the patch"]
  D --> E["Run it on the real data<br/>and push"]
  E --> F["Update the handoff"]
  F --> A
  classDef person fill:#DCE8FA,stroke:#2563C9,color:#10233F
  classDef assistant fill:#D5EFEC,stroke:#0B7A75,color:#0A2E2C
  class A,D,E person
  class B,C,F assistant
```

The researcher does the blue steps, the assistant the green ones. The assistant never pushes, never sees protected data, and never decides on a method.

## Install the skill

The repository follows the `SKILL.md` format for agent skills.

- **Claude:** pack the skill with the command below, or download it from the releases, and upload the file with your other skills. Create one project per study, and add the filled-in [instructions](../templates/project-instructions.md) and the handoff.
- **Other assistants:** give them `SKILL.md` and the `docs/` folder, as a skill where the format is supported and as attached files otherwise.

```bash
git clone https://github.com/abdihere/research-pipeline && cd research-pipeline
git archive --format=zip --prefix=research-study/ -o research-study.skill HEAD
```

Two separate skills complete it, and are installed in the same way:

| Skill | Used for |
| --- | --- |
| [ponytail](https://github.com/DietrichGebert/ponytail) | code: the smallest change that solves the task |
| [avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing) | prose: removes the patterns of machine-written text |

[`SKILL.md`](../SKILL.md) says what they may not change in a study. Without them, [Code](code.md) and [Writing](writing.md) hold the rules that a study needs.

## First message of a new study

```text
Start a new study with the research-study skill. Topic: ...
Data I have or can get: ...
What I already know or have seen in the data: ...
Begin at stage 1. Ask me what you need, then draft the question and hypotheses, the project
instructions, the handoff, the repository layout and the sync.json entry. Give me the commands
for each step.
```

## Responsibility and disclosure

- The researcher reviews every patch and answers for it, so commits carry the researcher's name. An assistant is not an author: the Committee on Publication Ethics [excludes AI tools from authorship](https://publicationethics.org/node/56046) because they cannot take responsibility for the work.
- The same statement asks authors to disclose how AI was used in writing, figures, and the collection or analysis of data. The declaration goes into the manuscript, in the form that the journal or university asks for. Keep a short note of the use during the study, because it is hard to reconstruct later.
- Data that may not be shared are not given to an assistant either. It works with simulated data and public files.
- References, quotations and numbers are checked against their sources, with the scripts and by reading. An assistant can state all three wrongly.
