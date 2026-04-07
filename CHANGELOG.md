# Changelog

## [Unreleased]

### Summary

Initial production-ready transformation of `fast_track_lib` into
`kunumi-agent-framework`.

### Added

- `src/kunumi_agent_framework/core/` — minimal, dependency-light core
  with `Agent`, `ToolBox`, `Worker`, `React`, `Action`, memory protocols,
  Pydantic validators, and configuration management.
- `src/kunumi_agent_framework/extras/` — optional sub-packages for
  `[memory]`, `[data]`, `[nlp]`, `[docs]`, `[bigdata]`.
- `pyproject.toml` with pinned (`==`) dependencies and extras groups.
- Full test suite in `tests/unit/` and `tests/integration/`.
- `docs/adr/` with ADRs for core/extras split and LiteLLM version pin.
- `docs/security-waivers.md` documenting the LiteLLM CVE waiver.
- `.env.example` with all environment variables documented.
- NumPy-style docstrings and complete type hints on all public APIs.
- `loguru`-based structured logging throughout.

### Changed

- Package name from `fast_track_lib` to `kunumi-agent-framework`.
- Build system from `setup.py` to `pyproject.toml` (hatchling).
- Source layout to `src/` layout per Python packaging best practices.
- Memory backends separated: `BasicMemory` + `DummyMemory` in core;
  `MemZeroMemory` moved to `extras/memory/`.
- Validators consolidated into `core/config.py`.

### Removed

- `setup.py` (replaced by `pyproject.toml`).
- Module-level `lotus` import in memory module (was a hard dependency).
- `print()` statements in production code (replaced by `loguru`).
