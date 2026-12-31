# The ten stages

The condition under "Move on when" decides whether a stage is finished.

## 1. Question

Write the background, the questions and the hypotheses. Each hypothesis has a direction, and each possible result has a meaning before any data are analysed.

- **Leaves behind:** study pages 00 to 02
- **Move on when:** every hypothesis states the result that would count against it
- **Example:** a study of face recognition models predicted that a transformation which raises their agreement with human judgements would also make their trait impressions more specific. Agreement rose in all 16 models and specificity did not change, so the hypothesis is reported as not supported.

## 2. Data

List sources, licences, exclusions and checksums, and record what has already been seen.

- **Leaves behind:** the data page and `datasets/MANIFEST.sha256`
- **Move on when:** data checks pass; access and sharing terms are written down
- **Example:** ratings that must be requested from their owner, and values per face derived from them, are never tracked. A public file stays in every later copy of the history.

## 3. Plan

Choose measures, tests, corrections, decision rules, and rules for problems.

- **Leaves behind:** the pages on measures and analysis
- **Move on when:** the outcome's zero point and direction have a stated meaning
- **Example:** an outcome is measured against people's own ratings. Zero therefore means as much overlap between traits as in human judgements, not no overlap.

## 4. Simulation

Run the whole analysis on simulated data, once with a planted effect and once with none. The last run uses new seeds, because the design was tuned on the earlier ones.

- **Leaves behind:** `results/analysis/synthetic/` and a summary of error rates and power
- **Move on when:** planted effects are found, false positives stay within the limit, and a final run with new seeds confirms it
- **Example:** in a study of mouse decisions, three tests gave too many false positives (0.083 and 0.073 against a limit of 0.07). The checks on simulated data led to eleven changes of the design before any neural data were loaded.

## 5. Freeze

Tag the code and record the exact environment. The tag never moves. Call the environment's Python by its path, so that no other version runs by accident.

- **Leaves behind:** a tag, checksums and a lock file with exact versions
- **Move on when:** a fresh clone at the tag passes the repository check
- **Example:** a tag named `prereg-freeze`, and a file with the checksum of every frozen file.

## 6. Registration

Submit the plan to OSF Registries, citing the tag and the full commit hash. Compare the status of each hypothesis (confirmatory, secondary, exploratory) with the form first.

- **Leaves behind:** the registration and its link in the code
- **Move on when:** it is submitted and the link is in the code
- **Example:** a registration that names the tag, the commit and the file with the checksums.

## 7. Real run

Run the frozen code once on the real data. Read the positive controls before any other result.

- **Leaves behind:** `results/analysis/real/` and a log of the run
- **Move on when:** outputs are committed; only the mode and the registration link differ from the tag
- **Example:** notebooks that stop in real mode until they contain a registration link.

## 8. Added analyses

Anything that was not registered goes into its own notebooks.

- **Leaves behind:** separate notebooks and an entry on the deviations page
- **Move on when:** each is labelled unregistered and listed on the deviations page
- **Example:** a wider range of penalties, tried after the registered run, is reported on a page of its own.

## 9. Write-up

Write the results pages, the discussion and the manuscript.

- **Leaves behind:** results pages and manuscript
- **Move on when:** every number is traced to an output file
- **Example:** titles of figures and slides overstate most often, so they are compared with the outputs like any number.

## 10. Release

Publish a GitHub release with a citation file.

- **Leaves behind:** a release and `CITATION.cff`
- **Move on when:** the release matches the text that cites it
- **Example:** a release named after the phase, which the poster and the manuscript cite.

## What may still change

| | Before the freeze | After registration | After the real run |
| --- | --- | --- | --- |
| Hypotheses, measures, tests | yes | only by an update to the registration, with date and reason | no; further ideas are added analyses |
| Registered code | yes | only the mode and the registration link | no |
| Registered pages | yes | no | no; later information goes on a new page |
| Results pages | do not exist | do not exist | yes |
| README, `references.bib`, talks | yes | yes | yes |

An exploratory study may skip stages 5 and 6. Its README says so, and none of its results is called confirmatory.
