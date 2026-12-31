# A work session

```mermaid
flowchart TB
  A["Run sync.py"] --> B{"All in sync?"}
  B -- "no" --> C["Do what it lists"] --> A
  B -- "yes" --> D["Prepare a patch and<br/>test it on a fresh clone"]
  D --> F["git am in the<br/>working copy"]
  F --> G{"Does a notebook<br/>need a new run?"}
  G -- "yes" --> H["Run it, compare the results,<br/>commit its outputs"] --> I["git push"]
  G -- "no" --> I
  I --> J["Update the handoff"]
  J --> K["Run sync.py"]
  classDef step fill:#DCE8FA,stroke:#2563C9,color:#10233F
  classDef ask fill:#FFF1D6,stroke:#B7791F,color:#3D2A06
  classDef check fill:#D5EFEC,stroke:#0B7A75,color:#0A2E2C
  class C,D,F,H,I,J step
  class B,G ask
  class A,K check
```

A change is written and tested in a fresh clone and reaches the working copy as a patch. Uncommitted files and local settings then cannot hide a mistake. Words in capitals are replaced with the values of the study.

## Check that everything is in sync

```bash
python3 ~/Papers/Tools/sync/sync.py          # last line: All in sync
```

## Prepare a patch

```bash
git clone https://github.com/OWNER/REPO scratch && cd scratch
```

Make the change in this clone, then:

```bash
git add -A && git commit -m "WHAT CHANGED"
git format-patch --start-number N -o ~/Papers/Tools/patches origin/main
python3 ~/Papers/research-pipeline/scripts/check_repo.py .    # last line: 0 failed
```

## Apply patches

```bash
cd REPO && git switch main && git pull --ff-only
git status --short          # no output
git log -1 --oneline        # BASE COMMIT
git am PATCHES/*.patch
git log --format='%h %an | %cn | %s' -N    # author and committer on every line
git push
```

If `git am` stops, `git am --abort` returns to the state before. The usual cause is a patch made on an older commit.

## Run a notebook that takes hours

```bash
tmux new -s run
cd REPO/notebooks && JUPYTER_PREFER_ENV_PATH=1 ENV/bin/python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 NOTEBOOK.ipynb 2>&1 | tee ~/Papers/Tools/NOTEBOOK.log
# leave with Ctrl+b then d; return with: tmux attach -t run
```

Call the environment's own Python by its path, as above. After `activate`, the command `jupyter` can still belong to another Python (a moved environment does this silently), and the results then come from other package versions.

## Commit its outputs

First check the Python version saved in the notebook (`metadata.language_info.version`) against the lock file. After a rerun, `scripts/compare_results.py` tells rounding from real changes. If it reports only rounding, restore the number files and commit the notebook and figures.

```bash
cd REPO && git add notebooks/NOTEBOOK.ipynb results/FOLDER && git status --short
git commit -m "Notebook NN: outputs" && git push
```

## Freeze

Only when the conditions of [stage 5](stages.md) are met. The tag never moves afterwards.

```bash
git tag -a TAG -m "MESSAGE" && git push origin TAG && git rev-parse 'TAG^{commit}'
```
