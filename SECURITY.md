# Security

## Supported versions
Fixes land on `main` and go out in the next release. Older versions get no back-ports.

## Private reporting channel
Email **padavano.anthony@gmail.com**. Do not open a public issue for a security report. Include the affected file or component, a minimal reproduction with synthetic mail data, and the impact as you understand it.

In scope: this repository's source, its Python package and container image, and the public demo at <https://uma.4444j99.dev>. Reports about credential handling, the send-authorization checks in `mail_send.py`, protected-sender rules, and redaction of the `/ops` payloads are especially useful.

Out of scope: vulnerabilities in Gmail, Outlook, iCloud, Mail.app, 1Password, or other third-party services. Report those to their vendors.

Do not include credentials, private records or exploit details in public issues.

## Response and disclosure
This project is maintained on a best-effort basis and sets no response-time guarantee. Please allow time for a fix to land before publishing details. Reporters are credited in the release notes if they want to be.

## Incident responsibility
The maintainer, [@4444J99](https://github.com/4444J99), owns triage, fixes, and disclosure. If a credential is exposed, rotate it at the provider first. Removing it from the repository does not revoke it.
