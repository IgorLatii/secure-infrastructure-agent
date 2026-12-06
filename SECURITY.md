# Security Policy

## Project Scope

Secure Infrastructure Agent is a research-oriented prototype for constrained, auditable, and read-only LLM-assisted infrastructure diagnostics.

The project is designed around least-privilege execution, explicit tool authorization, schema validation, target restrictions, and structured audit logging.

## Reporting a Security Issue

If you discover a security vulnerability in the project, please report it responsibly.

Please do not publish sensitive vulnerability details, working exploits, credentials, infrastructure information, or other confidential data in a public GitHub issue.

Instead, use GitHub's private vulnerability reporting feature for this repository when available.

Useful information in a report includes:

- affected component or version;
- description of the vulnerability;
- steps required to reproduce it;
- potential security impact;
- suggested mitigation, if known.

## Security-Relevant Issues

Examples include:

- bypass of tool authorization or target restrictions;
- schema-validation bypass;
- arbitrary command or PowerShell execution;
- injection that crosses the data-to-executable-code boundary;
- credential exposure to the LLM or tool interface;
- audit-trail bypass or manipulation;
- unintended write or remediation capability;
- other violations of the documented security boundaries.

## Operational Use

This project is a research prototype and should not be treated as a complete production security product.

Before use in a real environment, operators should independently review configuration, credentials, network access, target allowlists, audit storage, and infrastructure-specific security controls.