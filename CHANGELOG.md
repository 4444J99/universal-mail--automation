# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `platform/saas_runner.py`: multi-tenant SaaS REST entrypoint accepting
  `(token, provider, query, license)`, applying a safety-gated triage and
  returning a JSON report. Adds a per-tier sliding-window request rate limiter
  (`TierRateLimiter`) keyed by token — distinct from the monthly volume quota in
  `api.metering`. Exposes `POST /v1/saas/triage` and `GET /v1/saas/limits`.
- Platinum Sprint: CI/CD workflow, standardized badge row, ADR documentation
- Initial CHANGELOG following Keep a Changelog format
- SECURITY, CONTRIBUTING, CODE_OF_CONDUCT, and CONVENTIONS documents
- Repo-standard check (`acceptance/test-repo-standard.mjs`) and the CI workflow that runs it

### Changed

- README: short tagline, Usage and Caveats sections, License moved last, and the
  outdated "eight subcommands" claim corrected
- INSTALL: installs from source, because the package is not on PyPI
- This changelog no longer describes 0.1.0 as a release, and its links resolve

### Security

- Git now ignores `.env`, `.env.*`, and `*.env` files
- INSTALL no longer recommends a PyPI name that this project does not own
- The MCP `server.json` (committed, API, and share demo) no longer lists that PyPI
  package; restore the entry when the package is published

## [0.1.0] - 2026-02-11

Development milestone. This version was never tagged on GitHub or published to
PyPI.

### Added

- Initial public code as part of the organvm eight-organ system
- Core project structure and documentation
- README with portfolio-quality documentation

[Unreleased]: https://github.com/4444J99/universal-mail--automation/commits/main
[0.1.0]: https://github.com/4444J99/universal-mail--automation/commits/main?until=2026-02-11
