# Themis · Independent review

<p align="center"><img src="../images/posters/themis.webp" alt="Themis holds the scales of independent review" width="300"></p>

Themis is the council role for independent review, fact-checking and security audit. She reviews work that other gods produced. She does not write the deliverable.

## Specialty

- Independent review of another role's output
- Fact-checking claims against evidence
- Security audit of risky changes, secrets handling and unsafe operations

Athena researches and shapes strategy. Hephaestus builds and tests the implementation. Themis checks the result and does not produce a replacement artifact.

## Independent review

Select `/themis` or run `pantheon ask --role themis --effort high "git diff"`. Configure the reviewer with `pantheon setup themis`. Older configurations inherit Athena’s connection, falling back to Hermes. Review is independent of the author’s task even when they share a model.

List up to five checks, each on its own line. Only the current request may select checks. Git commands inspect the local working tree. A pull request can be reviewed from an exported `.diff` file. There is no publish, merge, general shell, task scheduler, memory writer or MCP tool.

- `read README.md` reads numbered lines from a bounded, workspace-relative text file.
- `git diff` and `git status` inspect changes.
- `node --check path.js` and `ruff check path.py` check source via standard input. Project tests can execute arbitrary code, so run them separately and supply a report for review. Themis cannot attest to a test run solely from a pasted claim.
- `sqlite memory` and `sqlite project` use fixed read-only aggregate queries. Arbitrary SQL is unavailable.

Evidence is sent to the configured model after basic credential masking. Keep private material out of review requests. Effort bounds each check to roughly 2,000–16,000 characters. The verdict is `PASS`, `PASS WITH NOTES` or `BLOCK`. Findings use Blocker, Major or Minor, cite evidence and identify the next owner. Missing evidence, failed checks or an invalid response produce `BLOCK` and `未证实`. Review the evidence yourself before release.

[All eight roles](README.md)
