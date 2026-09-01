# Security Policy

## Reporting a Vulnerability

**Do not open a public issue.** Disclose security vulnerabilities privately:

1. **Forgejo origin (preferred):** open a private security advisory at
   [git.zem.systems/muxcore/spool](https://git.zem.systems/muxcore/spool) → **Security** → **New advisory**
2. **GitHub mirror:** [Security Advisories](https://github.com/Muxcore-Media/spool/security/advisories) → **New draft security advisory**

Fill in the affected versions, severity, and a clear description with reproduction steps.

You will receive an acknowledgement within **72 hours**. After triage, we will
keep you informed of progress and coordinate a disclosure timeline.

### What to Include

- Affected catalog entry, tag, or version pin
- Steps to reproduce (e.g. which tag/module URL is wrong or unsafe)
- Impact (malicious module install, privilege escalation via a listed module, supply-chain substitution)
- Whether you plan to disclose publicly and your preferred timeline

## Scope

### In Scope

- **Catalog entries** — wrong, spoofed, or malicious module repo URLs or version pins
- **Tag presets** — tags that omit or replace security-critical modules without disclosure
- **Supply chain** — unexpected swaps of official Muxcore-Media modules for untrusted forks
- **Documentation** — security guidance in this repo that would lead operators to an unsafe setup

### Out of Scope

- Issues in MuxCore core fabric (report those to the [core repo](https://github.com/Muxcore-Media/core/security/advisories))
- Bugs inside an individual module (report to that module's repo)
- Infrastructure not controlled by MuxCore (user's reverse proxy, firewall, host OS)
- Social engineering, phishing, or physical attacks
- Vulnerabilities in dependencies of listed modules with no upstream patch available

## Disclosure Policy

1. Reporter submits a private report via Forgejo or GitHub Security Advisories
2. Maintainers triage within 72 hours and assign a severity
3. A fix is developed in a private fork; the reporter is credited (with permission) in the advisory
4. A GitHub Security Advisory is published in coordination with the fix release

We follow **coordinated disclosure**. Please give a reasonable window (30 days by default)
to patch before going public.

## Security Model

This repository is a **catalog**, not a running service. Its attack surface is the set of
module URLs and version pins operators will fetch and run:

- **Catalog → Operator**: does an entry point at a malicious or unexpected repo?
- **Tag → Runtime**: does a preset drop auth, rate limiting, or other security modules?
- **Third-party spool**: see below — untrusted spools can redefine the entire module set

Bugs inside a listed module belong in that module's security process, not here.


## Third-Party Spool Security

### WARNING

Using a third-party spool (`--spool <url>`) means you are trusting an external source to define which modules run on your system. Third-party spools can:

- List modules that contain malicious code
- Point to forks with backdoors or data exfiltration
- Omit security-critical modules (e.g., auth, rate limiting)
- Specify outdated versions with known vulnerabilities
- Change their module list at any time without notice

**Modules run with the same privileges as the core process.** A malicious module can access your filesystem, network, environment variables, and any data MuxCore manages.

### Before Using a Third-Party Spool

1. Audit the spool's module list and versions
2. Verify each module repo is what it claims to be
3. Check that security modules (auth, rate limiting) are included and not replaced with stubs
4. Pin to a specific commit/tag, not a floating branch
5. Run MuxCore in a sandboxed environment first

### Official Spool

The official MuxCore spool is at:

```
https://github.com/Muxcore-Media/spool
```

The MuxCore project makes no guarantees about modules sourced from third-party spools. Use at your own risk.

## Safe Harbor

We will not pursue legal action against security researchers who:

- Test against their own MuxCore instance or one they have explicit permission to test
- Avoid accessing or modifying data that does not belong to them
- Make a good-faith effort to avoid degradation of service during testing
- Follow this policy's reporting and disclosure process
