# ShadowSec

**Know when your public digital exposure changes.**

ShadowSec is a consent-based personal digital-exposure monitoring project. Instead of claiming to calculate a precise impersonation-risk score, it establishes a baseline of supported public signals and highlights what changes on later runs.

## New: local mailbox review (Gmail and Outlook)

Discover possible forgotten accounts and mailing lists from your own mailbox. This independent module is free and uses read-only OAuth, with no paid service or AI API. It produces a private local HTML report with account evidence, mailing-list groups, protected sender flags and links for manual review in the provider.

**Try it immediately without connecting your mailbox:**

```bash
python -m mailbox_review demo --open
```

For real Gmail or Outlook, follow the [mailbox review setup guide](docs/mailbox-review.md). Both providers require your own one-time app registration and browser consent. No tokens or email bodies are persisted. Unsubscription and account closure are manually confirmed in your mail provider or the service website; ShadowSec does not contact arbitrary unsubscribe endpoints.

[![Mailbox review CI](https://github.com/leongxudong/ShadowSec/actions/workflows/mailbox-review.yml/badge.svg)](https://github.com/leongxudong/ShadowSec/actions/workflows/mailbox-review.yml)

Validation uses synthetic provider HTTP contracts and local report generation on Linux, Windows and macOS. Live authenticated personal-mailbox tests require account-owner consent and are not claimed by CI.

## The problem

Professionals intentionally maintain a public presence on LinkedIn, GitHub, portfolios and other sites. The useful security question is therefore not:

> "How exposed am I, from 0 to 100?"

It is:

> **"Has something new appeared in my public attack surface that I should review?"**

ShadowSec is designed around that second question.

## Current workflow

The private execution layer currently performs passive collection using:

- Maigret username/profile discovery
- GitHub public-profile metadata

A run produces a reusable baseline snapshot. A later run can compare against that baseline and report:

- **NEW PROFILE MATCH** — a username/profile URL appears that was not in the baseline
- **PROFILE NO LONGER RETURNED** — a previously observed match disappears
- **GITHUB FIELD CHANGED** — a supported public profile field changes
- **NO EXPOSURE CHANGES DETECTED** — supported signals remain stable

Username matches can be false positives. ShadowSec treats them as review candidates, not proof that a profile belongs to the assessed person.

## Why there is no risk score

Earlier POC versions used a hand-weighted 0–100 impersonation-risk score. That was removed because the precision was not empirically calibrated and could imply more certainty than the collectors support.

The current design reports observable evidence and change events instead.

## Public repository vs private core

This public repository contains:

- the project explanation
- a mobile-first sample interface
- sample/demonstration content
- independent, executable mailbox review for Gmail and Outlook

The public interface does **not** send personal data to an unrestricted live OSINT service.

The public-profile collection, baseline and comparison logic is developed separately in a private execution repository so credentials, operational configuration, scan history and personal assessment output are not exposed through the public project.

## Target operating model

```text
consented identity
      ↓
passive public collection
      ↓
current snapshot
      ↓
compare with private baseline
      ↓
new / removed / changed exposure
      ↓
review and remediate if necessary
```

A future self-hosted monitoring mode can schedule the comparison and alert only when supported exposure changes are detected.

## Remediation philosophy

ShadowSec is not designed to make professionals disappear from the Internet. The target state is **controlled professional visibility**:

### Keep authoritative professional presence

Usually useful to keep public:

- professional name
- current role and employer
- skills and certifications
- LinkedIn
- GitHub and portfolio
- selected professional achievements

### Reduce unnecessary aggregation

Where practical, remove stale or unnecessary copies that centralise contact and identity data, such as old CV mirrors and third-party people-search/data-broker profiles.

### Protect high-value identity accounts

Use passkeys or phishing-resistant MFA on email, LinkedIn, GitHub and other accounts that anchor professional identity.

## Responsible use

ShadowSec is intended for self-assessment or assessment of a person who has explicitly consented. Do not use it to build dossiers on arbitrary people, bypass access controls, scrape private accounts or obtain non-public personal information.

## Status

**Public exposure monitor:** V1 architecture / active POC, with baseline and delta comparison implemented in the private core. Automated recurring notification is a future enhancement.

**Mailbox review:** independent public tool; see its CI and [acceptance checklist](docs/mailbox-review.md#validation-and-acceptance).
