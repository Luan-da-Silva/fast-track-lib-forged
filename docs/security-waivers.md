# Security Waivers

## Waiver: LiteLLM Version Pin

| Field | Value |
|-------|-------|
| **Package** | `litellm` (indirect, via `aisuite` / `lotus`) |
| **Pinned Version** | Managed transitively by `uv.lock` |
| **CVE** | CVE-2024-6587 (SSRF in `/key/generate`, severity HIGH) |
| **Reason for Pin** | Upgrade requires integration testing with Kunumi `aisuite` fork and `lotus`. Not yet validated. |
| **Responsible** | PM / Security Lead |
| **Scheduled Review** | Next quarterly security review or upon `aisuite` fork update, whichever comes first. |
| **Conditions for Lift** | 1) `aisuite` fork tested with patched `litellm`. 2) `lotus` verified. 3) `pip-audit` clean. |
| **ADR Reference** | `docs/adr/0002-litellm-version-pin.md` |
