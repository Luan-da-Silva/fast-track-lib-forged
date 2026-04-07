# Verification Report

## Metadata

- **Date**: 2026-04-07
- **Package**: kunumi-agent-framework 0.1.0
- **Python**: 3.11.15

## Results

| # | Criterion | Command | Result |
|---|-----------|---------|--------|
| 1 | Non-regression | `pytest tests/` | **PASS** — 199 tests passed |
| 2 | Unit coverage — core | `pytest --cov=src/kunumi_agent_framework/core --cov-fail-under=80 tests/unit/` | **PASS** — 85% (threshold: 80%) |
| 3 | Integration coverage | `pytest --cov=src --cov-fail-under=60 tests/integration/` | **PASS** — 73% (threshold: 60%) |
| 4 | Static analysis | `mypy --strict src/` | **PASS** — 0 errors in 16 source files |
| 5 | Linting + docstrings | `ruff check src/ tests/` | **PASS** — all checks passed |
| 6 | Complexity | `radon cc -n D src/` | **PASS** — no function rated D or worse |
| 7 | Dependency security | `pip-audit` | **PASS** — no HIGH vulnerabilities in project deps (only pip tool itself has advisories) |
| 8 | Secrets | `detect-secrets scan src/` | **PASS** — no secrets detected |

## Coverage Breakdown

### Unit (core modules)

| Module | Stmts | Miss | Cover |
|--------|-------|------|-------|
| core/__init__.py | 7 | 0 | 100% |
| core/action.py | 59 | 0 | 100% |
| core/agent.py | 244 | 49 | 80% |
| core/config.py | 168 | 21 | 88% |
| core/memory.py | 17 | 0 | 100% |
| core/react.py | 79 | 16 | 80% |
| core/skills.py | 13 | 0 | 100% |
| **TOTAL** | **587** | **86** | **85%** |

### Integration (full src/)

| Module | Cover |
|--------|-------|
| Total (650 stmts) | 73% |

## Notes

- `radon cc -n C src/` shows one C-grade function: `react_parser` (expected for a regex-heavy parser)
- Extras packages (memory/mem0, data, nlp, docs, bigdata) are stubs with lazy imports; no unit tests needed
- `uv.lock` generated successfully (250 packages resolved)
