# Kunumi Agent Framework

A lightweight Python framework for building LLM-powered AI agents with configurable roles, behavior trees, pluggable memory systems, and bandit-gated tool calling.

## Installation

```bash
# Core only (minimal dependencies)
uv add kunumi-agent-framework

# With specific extras
uv add kunumi-agent-framework[memory]   # mem0ai, neo4j
uv add kunumi-agent-framework[data]     # pandas, duckdb
uv add kunumi-agent-framework[nlp]      # spacy, bertopic
uv add kunumi-agent-framework[docs]     # docling
uv add kunumi-agent-framework[bigdata]  # kaggle
```

## Quick Start

### Programmatic API

```python
from kunumi_agent_framework.core.agent import Agent
from kunumi_agent_framework.core.memory import DummyMemory

agent = Agent(
    role="You are a helpful assistant",
    client_params={"model": "azure:gpt-4.1-mini:2024-12-01-preview", "temperature": 0.7},
    memory=DummyMemory(),
)
response = agent.answer("Hello!")
```

### YAML-driven Configuration

```yaml
# conf/roles.yml
my_agent:
  client_params:
    model: "azure:gpt-4.1-mini:2024-12-01-preview"
    temperature: 0.7
  role: "You are a helpful assistant"
  skills: []
  memory:
    enable: true
    type_: dynamic
    contextual: false
    memory_params:
      window_size: null
      token_limit: 108000
  chunking:
    chunker: sentencechunker
    chunker_params:
      chunk_size: 64
  summarizer:
    enable: false
```

### Global Configuration

```python
import kunumi_agent_framework

kunumi_agent_framework.configure(
    project_root="/path/to/my/project",
    default_llm="azure:gpt-4.1-mini:2024-12-01-preview",
    default_embedding="qwen-embed",
    embedding_endpoint="http://localhost:8080/embeddings",
    default_temperature=0.3,
)
```

## Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI / Azure API key | `sk-proj-abc123...` |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL | `https://my-resource.openai.azure.com/` |
| `ANTHROPIC_API_KEY` | Anthropic API key | `sk-ant-abc123...` |
| `EMBEDDING_API_TOKEN` | Remote embedding service token | `kunumi-fast-track-team-2026` |
| `BRAVE_API_KEY` | Brave Search API key | `BSA-abc123...` |
| `GEMINI_API_KEY` | Google Gemini API key | `AIza...` |
| `KAGGLE_USERNAME` | Kaggle username | `myuser` |
| `KAGGLE_KEY` | Kaggle API key | `abc123def456` |

## Extras Groups

| Group | Packages | Purpose |
|-------|----------|---------|
| `[memory]` | mem0ai, neo4j, langchain-neo4j, rank-bm25, py2neo, netgraph | Graph-based and semantic memory |
| `[data]` | pandas, duckdb | Data processing and in-process analytics |
| `[nlp]` | spacy, bertopic, textblob, textstat | NLP analysis and topic modeling |
| `[docs]` | docling | Document parsing and conversion |
| `[bigdata]` | kaggle | Kaggle dataset access |

## Development

```bash
uv sync --all-extras --group dev
uv run pytest
uv run mypy --strict src/
uv run ruff check src/
```

## License

MIT
