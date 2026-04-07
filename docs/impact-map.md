# Impact Map — Kunumi Agent Framework

## Public Entry Points

| Entry Point | Contract |
|-------------|----------|
| `create_agent(role, model, ...)` | Returns `Agent` with configured memory, tools, summarizer |
| `build_office(agent_path, ...)` | Returns `Dict[str, Agent]` from YAML config |
| `Agent.answer(task)` | Returns `str` response |
| `React.answer(task)` | Returns `str` via ReAct loop |
| YAML config files | Validated by Pydantic models at boundary |

## Core / Extras Separation

| Module | Destination | Justification |
|--------|-------------|---------------|
| Config, path resolution | `core/config.py` | No heavy deps |
| Agent, ToolBox, Worker, bandits | `core/agent.py` | Core orchestration |
| React loop | `core/react.py` | Core pattern |
| Action, @action | `core/action.py` | py_trees integration |
| BasicMemory, DummyMemory | `core/memory.py` | Protocol + no-op |
| Skills Protocol | `core/skills.py` | Interface only |
| MemZeroMemory | `extras/memory/` | Requires mem0ai |
| DynamicMemory, EntityMemory | `extras/data/` | Requires duckdb, pandas |
| Text metrics | `extras/nlp/` | Requires spacy, bertopic |
| Docling adapters | `extras/docs_processing/` | Requires docling |
| Kaggle adapter | `extras/big_data/` | Requires kaggle |

## Risk Areas

- `behaviors.py` has circular dependencies with `utils/agent.py`
- `lotus` module-level init in `memory.py` forces hard dependency
- No existing test suite — all tests must be written from scratch

## Notebooks → Symbols

| Notebook | Symbols Used |
|----------|-------------|
| `fast_track_lib_usage.ipynb` | `build_office`, `OfficeOpts` |
| `react_agent.ipynb` | `React`, `Agent`, `create_agent` |
| `tool_calling_example.ipynb` | `create_agent`, `Agent.answer` |
| `semantic_toolbox_example.ipynb` | `SemanticToolBox`, `create_agent` |
