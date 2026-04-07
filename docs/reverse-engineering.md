# Reverse Engineering Report — fast_track_lib

## Modules and Public Symbols

### Core
| Module | Public Symbols |
|--------|----------------|
| `fast_track_lib/__init__.py` | `Config`, `configure`, `get_project_root`, `resolve_conf_path`, `resolve_role_path`, `resolve_path`, `set_default_llm`, `set_default_embedding`, `set_default_temperature`, `get_config`, `create_agent` |
| `fast_track_lib/api.py` | `create_agent` |
| `core/action.py` | `Action`, `action` |
| `core/react.py` | `React` |
| `core/behaviors.py` | `Smith`, `Critic`, `SanityCheck`, `DataEngineer`, `WebSearcher`, `AcademicSearcher`, `Reactor` |
| `core/memory/memory.py` | `BasicMemory`, `DummyMemory`, `DynamicMemory`, `ReactiveMemory`, `EntityMemory`, `MemZeroMemory`, `LogMemory` |
| `core/embeddings/models.py` | `RemoteEmbeddingModel`, `embedding_factory` |
| `core/clustering/methods.py` | `AbstractClustering`, `KMeansClustering`, `cluster_method_factory` |
| `core/deduper/methods.py` | `NaiveDeduper` |
| `core/models/pricing.py` | `AdaptativePricing`, `PricingSystem` |

### Utils
| Module | Public Symbols |
|--------|----------------|
| `utils/agent.py` | `Agent`, `ToolBox`, `SemanticToolBox`, `Worker`, `WorkingMemory`, `BucketStats`, `ToolBandit`, `ThompsonBandit`, `ThresholdFilter`, `Summarizer`, `get_client`, `prepare_lrm_config`, `_caller` |
| `utils/validators.py` | `AgentValidator`, `MemoryValidator`, `ClientParamsValidator`, `SummarizerValidator`, `ChunkingValidator` |
| `utils/office_builder.py` | `OfficeBuilder`, `OfficeOpts`, `build_office`, `memory_factory`, `set_blackboard` |
| `utils/general.py` | `load_yaml`, `load_conf_yaml`, `read_txt_file`, `check_path`, `debug_logger`, `read_json` |
| `utils/parsers.py` | `react_parser`, `parse_questions_block`, `parse_subtasks_block`, `parse_requirements_block`, `parse_status_reason`, `extract_tasks` |
| `utils/factories.py` | `chunker_factory` |
| `utils/decorators.py` | `ttl_function`, `TTLExceededError` |

## Import Graph

See `docs/impact-map.md` for the full dependency analysis.

## YAML Configuration Structure

Agent definitions follow this schema:
```yaml
agent_name:
  client_params:
    model: "provider:model_name"
    temperature: 0.7
  role: "System prompt text or path/to/role.txt"
  skills:
    - skill_name_1
    - skill_name_2
  memory:
    enable: true
    type_: dynamic
    contextual: false
    embedding_model: "all-MiniLM-L6-v2"
    memory_params:
      window_size: null
      token_limit: 108000
  chunking:
    chunker: sentencechunker
    chunker_params:
      chunk_size: 64
      chunk_overlap: 32
      min_sentences_per_chunk: 1
  summarizer:
    enable: false
    min_interactions: 10
    padding: 0.8
```

## Notebooks

Located in `examples/`: usage demos, ReAct, tool calling, semantic toolbox, wave chunker.

## Pendencias

- Requirements.txt referenced by setup.py but not found in repo
- `lotus` module-level import in memory.py creates hard dependency
- `behaviors.py` mixes core agent logic with search/data engineering
