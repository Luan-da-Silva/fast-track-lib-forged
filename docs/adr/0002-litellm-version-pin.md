# ADR-0002: LiteLLM Version Pin

## Status

Accepted

## Context

LiteLLM (an indirect dependency via `aisuite` and `lotus`) has a
recent CVE (CVE-2024-6587 — SSRF in `/key/generate` endpoint, severity HIGH).
Upgrading to a patched version requires validation against the Kunumi
`aisuite` fork and `lotus` integration, which has not yet been performed.

## Decision

* Pin the LiteLLM version that ships with our current `aisuite` fork.
  The exact version is managed transitively — we do **not** declare
  `litellm` as a direct dependency, but the lock file (`uv.lock`)
  captures the resolved version.
* Document this pin as a **security waiver** in
  `docs/security-waivers.md`.
* The waiver must be reviewed by the PM before any release that includes
  `litellm` in its dependency tree.
* Conditions for lifting the pin:
  1. `aisuite` fork is tested with a `litellm` version ≥ the patched
     release.
  2. `lotus` integration is verified against the same version.
  3. `pip-audit` passes with zero HIGH/CRITICAL findings.

## Consequences

### Positive

* The framework can ship without blocking on the LiteLLM CVE
  while a proper fix is validated.
* The waiver is explicitly documented and reviewed — no silent risk
  acceptance.

### Negative

* Users who deploy with the `/key/generate` endpoint exposed are at
  risk until the waiver is lifted.
* The PM must actively track the upstream fix timeline.
