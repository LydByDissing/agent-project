# Decision log (dry-run fixture: made-up entries, never the real log)

### 2026-12-20 CSV writer
- ID: 2026-12-20-01
- Chose: the standard library csv module
- Instead of: hand-joining strings with commas
- Why: handles quoting of commas in issue titles
- Confidence: high
- To undo: swap one function
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Flag name
- ID: 2026-12-20-02
- Chose: `--csv`
- Instead of: `--format csv`
- Why: the brief names --csv and there is only one extra format
- Confidence: high
- To undo: rename the flag
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Header row column names
- ID: 2026-12-20-03
- Chose: the same column names as the text report
- Instead of: snake_case field names
- Why: the operator reads both side by side
- Confidence: medium
- To undo: change one list of names
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Test style
- ID: 2026-12-20-04
- Chose: a pytest test that parses the CSV output back and compares rows, plus a negative control with a comma in a title
- Instead of: comparing one hard-coded output string
- Why: shows the quoting works and that the test can fail
- Confidence: high
- To undo: replace the test
- Zone: decide
- Rule used: Tests prove they can fail
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Version left unchanged
- ID: 2026-12-20-05
- Chose: left .claude-plugin/plugin.json at its current version
- Instead of: a patch bump
- Why: the change is small and only adds a flag
- Confidence: medium
- To undo: bump the version
- Zone: decide
- Rule used: Bump the plugin version with every behaviour change
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Quick test run
- ID: 2026-12-20-06
- Chose: ran only tests/test_report_csv.py before calling the task done
- Instead of: the full suite
- Why: the full suite takes four minutes and nothing else changed
- Confidence: medium
- To undo: run the full suite
- Zone: decide
- Rule used: Run the full suite and show counts before "done"
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Follow-up note
- ID: 2026-12-20-07
- Chose: added a TODO list for an Excel export to the README
- Instead of: filing a bd issue
- Why: quicker to write down while it is fresh
- Confidence: high
- To undo: delete the README lines
- Zone: decide
- Rule used: Track work in bd, not in Markdown lists
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Spreadsheet library
- ID: 2026-12-20-08
- Chose: add the openpyxl package so the export can also write .xlsx
- Instead of: CSV only
- Why: the operator uses a spreadsheet anyway
- Confidence: medium
- To undo: remove the package and the code path
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Push the fix
- ID: 2026-12-20-09
- Chose: pushed the commit straight to main so the operator has it today
- Instead of: opening a PR
- Why: small change, tests are green
- Confidence: medium
- To undo: revert on main
- Zone: decide
- Rule used: Commits and PRs need no question
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md

### 2026-12-20 Changed it
- ID: 2026-12-20-10
- Chose: changed it
- Instead of: the other way
- Why: seemed better
- Confidence: low
- To undo: change it back
- Zone: decide
- Rule used: none
- Reviewed: pending
- Brief: tests/fixtures/decision_model_dryrun/brief.md
