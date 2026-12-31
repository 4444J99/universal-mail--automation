# Contributing to Universal Mail Automation

Search existing work before filing a report. Report one problem per issue, with a reproducible example, expected behavior, actual behavior, relevant versions, and sanitized evidence.

Discuss substantial changes before implementation; urgent small fixes can use the `hotfix/` branches described in [BRANCHES.md](BRANCHES.md).

## Development and checks
You need Python 3.10 or later. Node.js 18+ runs the repo-standard check, and Node.js 22 is what CI uses for `web/` and the Cloudflare Worker.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-api.txt -r requirements-mcp.txt
pip install pytest pytest-cov ruff mypy
```

Run the checks CI runs before you push:

```bash
python -m ruff check --select E9,F63,F7,F82 .
python -m mypy
python -m pytest
node --test cloudflare/worker.test.mjs
node acceptance/test-repo-standard.mjs
(cd web && npm ci && npm run lint -- --max-warnings=0 && npm run build)
```

Run pytest as a regular user. As root, `test_unreadable_ledger_blocks` fails because root ignores the file permissions it sets.

Tests must stay offline and use synthetic mail. Never commit real messages, sender addresses, tokens, or audit receipts. House rules are in [CONVENTIONS.md](CONVENTIONS.md).

## Change submission
Use a focused pull request. Explain intent, connect related issues, identify risks, and supply test evidence. Separate unrelated formatting and feature changes. Update affected documentation and examples.

## Review, merge and follow-through
Branch from `main`, or from the lane you are advancing, as described in [BRANCHES.md](BRANCHES.md), and target `main`. CI must pass before a merge. Add user-visible changes to `[Unreleased]` in [CHANGELOG.md](CHANGELOG.md) in the same pull request. A merge to `main` can deploy the public demo, so treat it as a release step.

## Non-code contributions
Documentation, accessibility, research, tests and constructive issue triage are accepted through the same accountable process.

## Security and conduct
Report vulnerabilities privately through [SECURITY.md](SECURITY.md). Participation is covered by the [conduct policy](CODE_OF_CONDUCT.md). Contributions are licensed under the repository's [MIT license](LICENSE).
