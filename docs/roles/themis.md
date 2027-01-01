# Themis · Independent review

<p align="center"><img src="../images/posters/themis.webp" alt="Themis holds the scales of independent review" width="300"></p>

Themis is the council role for independent review, fact-checking and security audit. She reviews work that other gods produced. She does not write the deliverable.

## Intended specialty

- Independent review of another role's output
- Fact-checking claims against evidence
- Security audit of risky changes, secrets handling and unsafe operations

Athena researches and shapes strategy. Hephaestus builds and tests the implementation. Themis checks the result and does not produce a replacement artifact.

## Current source

This repository documents Themis with a role guide, [poster](../images/posters/themis.webp) and [avatar](../../pantheon/web/static/avatars/themis.png). The current runtime does **not** register Themis as a selectable agent.

Until Themis is registered in `pantheon/roles/`, review still runs through the existing specialists and Skills, including `review-code-change`. Do not expect `pantheon ask --role themis` to succeed.

[All eight roles](README.md)
