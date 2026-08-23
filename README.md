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

## Remediation philosophy: stay visible, reduce exploitable exposure

ShadowSec is not designed to make professionals disappear from the Internet. The goal is **controlled professional visibility**: remain easy for recruiters, clients and peers to discover while reducing unnecessary exposure that enables impersonation, phishing or personal targeting.

### Keep public

These usually support professional reachability and credibility:

- professional name
- current role and employer
- skills and certifications
- LinkedIn profile
- GitHub and portfolio
- selected employment history
- publications, projects and professional achievements

### Keep public with controls

Useful channels should remain reachable, but separated from high-value personal accounts:

- dedicated professional email alias
- portfolio contact form
- professional social accounts
- public GitHub identity with private email protected

A recruiter should still have a clear way to contact you without requiring your personal mobile number or primary personal mailbox to be publicly indexed.

### Remove or restrict

These usually add little recruiter value while materially increasing impersonation or privacy risk:

- personal mobile number
- personal email address
- home address or precise residential location
- date of birth and identity-document information
- family details
- private social-media identities
- obsolete public CVs containing unnecessary personal contact information

### Reduce broker aggregation, not authoritative presence

Where practical, ShadowSec recommends removing or opting out of third-party data-broker copies while preserving authoritative professional sources.

For example:

- **Keep:** LinkedIn, personal portfolio, GitHub, professional publications
- **Remove / opt out:** RocketReach, Apollo, SignalHire, ContactOut, stale CV mirrors and similar aggregator copies where feasible

This keeps recruiter discoverability intact while reducing the number of third parties that centralise and redistribute contact data.

## Two separate outcomes

ShadowSec should distinguish **professional visibility** from **sensitive exposure** rather than treating all public information as bad.

An ideal result may look like:

- Professional visibility: **High**
- Sensitive exposure: **Low**
- Impersonation risk: **Low to Medium**

The target state is not invisibility. It is a strong, authoritative professional presence with minimal unnecessary personal data attached to it.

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
