# ADR-0001: Core / Extras Separation

## Status

Accepted

## Context

The original `fast_track_lib` repository mixed heavy optional dependencies
(mem0ai, neo4j, langchain-neo4j, spacy, bertopic, docling, kaggle, lotus,
sentence-transformers) with the core agent orchestration logic. This made
the base installation slow and fragile — a CVE in any optional dependency
blocked all consumers, and researchers who only needed simple LLM agents
were forced to install NLP and graph-database libraries.

ISO/IEC 25010 sub-attributes driving this decision:

* **Modularidade** — each concern installable independently.
* **Modificabilidade** — extras evolve on their own release cadence.
* **Portabilidade** — core runs on vanilla Python 3.11 + a handful of
  lightweight packages (pydantic, loguru, jinja2, pyyaml, numpy, tiktoken).

## Decision

1. **`src/kunumi_agent_framework/core/`** contains only modules that depend
   on the base `[project.dependencies]` declared in `pyproject.toml`.
   No module in `core/` imports from `extras/`.

2. **`src/kunumi_agent_framework/extras/<group>/`** hosts domain-specific
   adapters. Each group maps to an optional-dependency group in
   `pyproject.toml`:

   | Group | Directory | Key Dependencies |
   |-------|-----------|-----------------|
   | `[memory]` | `extras/memory/` | mem0ai, neo4j, langchain-neo4j |
   | `[data]` | `extras/data/` | pandas, duckdb |
   | `[nlp]` | `extras/nlp/` | spacy, bertopic, textblob, textstat |
   | `[docs]` | `extras/docs_processing/` | docling |
   | `[bigdata]` | `extras/big_data/` | kaggle |

3. Extras may import from `core` (the inverse is prohibited).

4. Extras are **independent of each other** — no cross-extra imports.

5. The package root `__init__.py` re-exports **only** core symbols.
   Extras are accessed via explicit imports
   (e.g., `from kunumi_agent_framework.extras.memory import MemZeroMemory`).

## Consequences

### Positive

* Base installation is fast and has a minimal attack surface.
* Consumers install only the extras they need.
* A CVE in an optional dependency does not block core consumers.
* Each extras group can have its own test matrix and release notes.

### Negative

* Researchers used to `from fast_track_lib import *` must update imports.
  Deprecation warnings guide the migration (see ADR-0005, if needed).
* Maintaining multiple optional-dependency groups adds packaging complexity.
* Some source modules that used `lotus` at module level (e.g., the old
  `DynamicMemory.retrieve`) had to be refactored to lazy imports or moved
  entirely to extras.
