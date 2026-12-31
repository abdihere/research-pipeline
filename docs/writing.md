# Writing

The reader of a repository knows nothing of the meetings, messages and drafts behind it. The pages give one coherent account: plain, precise, declarative, and as strong as the evidence allows. Field terms, conventional passives, and hedges that carry real uncertainty stay.

A stranger must be able to tell why each heading, opening sentence and caption is there. What only the author would understand is rewritten:

| Written for the author | Written for the reader |
| --- | --- |
| "Two things to say when reporting H1" | "Scope of the H1 result" |
| "Report this as an analysis requested after the run" | "Unregistered, descriptive." |
| "Nothing here changes H1" | delete; the status label already says it |
| "Read it as: those further right leak less" | "Among models of similar accuracy, the more aligned ones have lower excess leakage." |
| "The quick fix did not work" | "Raising alignment with a linear transformation leaves leakage unchanged." |

State each limit once, in the section on scope, and give results without attached disclaimers. Status labels (registered, unregistered, post hoc) and recorded deviations always stay. `scripts/check_repo.py` warns about typical phrases, but it cannot replace the reading.

## References

Nothing is cited from memory alone. The check compares title, year, authors, volume and pages with the record of each DOI:

```bash
cd REPO && python3 ~/Papers/research-pipeline/scripts/check_references.py references.bib notes README.md   # last line: 0 failed
```

It cannot judge whether a source supports the sentence that cites it, or whether a quotation is exact. Both are checked in the source itself. New references go into Zotero first; see [Sync](sync.md).
