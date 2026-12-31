# Notebooks and code

- Start a notebook with its question, status (registered, unregistered or preparation), inputs and outputs. Its text must match its settings: if the file is saved in real mode, it must not say that synthetic mode is the default.
- Fix seeds. Write every reported number to a `facts_NN.json`, and take the numbers in the text from there.
- Put code used by two notebooks in the phase module. Copies drift apart. Frozen notebooks stay as they are.
- Round scores (for example to 9 decimals) before ranking them. Otherwise the last bit of a floating-point number decides ties, and rank correlations change with the package versions.
- Assert what the code relies on, such as row order, shapes and counts, because a silent assumption fails on the next dataset.
- Commit a new notebook without outputs first, then its outputs after the run. Save the JSON with `json.dumps(nb, indent=1, sort_keys=True, ensure_ascii=False) + "\n"`, which matches nbconvert.
- State what was tested and on what: synthetic data, a fast mode, or not run.

## Readable code

Supervisors, reviewers and later students read the code. Readable comes before short.

- One statement per line, at most 100 characters. `ruff format` with the repository's `ruff.toml` does the layout; frozen files are listed there as excluded.
- A name says what the value is: `human_corr`, not `C`. Single letters are for symbols that the study pages define, for `i` and `j`, and for coordinates.
- A function does one thing, in about 40 lines or fewer. Its docstring says in one line what it returns, with shape or unit when they are not obvious.
- A cell does one step, and the text above it says what the step is and why it is needed. Calculation and plotting are in separate cells.
- Comments give the reason for a choice, not a translation of the code.
- Settings stand at the top with a name and a short explanation. No unexplained numbers further down.

Changes of layout get a commit of their own, made with `scripts/format_code.py REPO`, which proves that the syntax tree, the text and the outputs are unchanged. New names, docstrings and split functions follow in separate commits, one notebook at a time, with the results on synthetic data compared before and after.
