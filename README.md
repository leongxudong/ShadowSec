# ShadowSec

**See what your digital shadow reveals.**

ShadowSec is a consent-based personal OSINT exposure assessment project. It is designed to help people understand what professional identity information is publicly discoverable, how separate pieces of information can combine into impersonation risk, and what to do about it.

## V0 scope

The first version focuses on passive, low-cost checks:

- username/profile discovery
- GitHub public-profile exposure
- cross-platform identity correlation
- exposure categorisation
- impersonation-risk explanation
- actionable remediation guidance

The public repository contains the mobile-first interface, project documentation and sample data. Live collection/orchestration is developed separately and the public demo does not perform unrestricted OSINT collection.

## Product model

### Quick Scan
A limited one-off assessment through the ShadowSec web interface.

### Self-hosted Monitor
Users who want recurring monitoring run ShadowSec in their own environment and supply their own compute, API quotas and email configuration. The intended workflow is:

`baseline -> scheduled passive re-scan -> diff -> risk change -> alert`

## Responsible use

ShadowSec is intended for self-assessment or assessment of a person who has explicitly consented. Do not use it to build dossiers on arbitrary individuals, bypass access controls, scrape private accounts, or obtain non-public personal information.

## Status

V0 proof of concept under active development.
