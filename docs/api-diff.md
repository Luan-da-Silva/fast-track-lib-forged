# API Diff — Before / After Transformation

## Core Symbols

| API Before (fast_track_lib) | API After (kunumi_agent_framework) | Status |
|---|---|---|
| `fast_track_lib.Config` | `kunumi_agent_framework.Config` | Migrated |
| `fast_track_lib.configure()` | `kunumi_agent_framework.configure()` | Migrated |
| `fast_track_lib.get_config()` | `kunumi_agent_framework.get_config()` | Migrated |
| `fast_track_lib.get_project_root()` | `kunumi_agent_framework.get_project_root()` | Migrated |
| `fast_track_lib.resolve_conf_path()` | `kunumi_agent_framework.resolve_conf_path()` | Migrated |
| `fast_track_lib.resolve_role_path()` | `kunumi_agent_framework.resolve_role_path()` | Migrated |
| `fast_track_lib.resolve_path()` | `kunumi_agent_framework.resolve_path()` | Migrated |
| `fast_track_lib.create_agent()` | Planned for future migration | Pending |
| `utils.agent.Agent` | `core.agent.Agent` | Migrated |
| `utils.agent.ToolBox` | `core.agent.ToolBox` | Migrated |
| `utils.agent.Worker` | `core.agent.Worker` | Migrated |
| `utils.agent.WorkingMemory` | `core.agent.WorkingMemory` | Migrated |
| `utils.agent.ToolBandit` | `core.agent.ToolBandit` | Migrated |
| `utils.agent.ThompsonBandit` | `core.agent.ThompsonBandit` | Migrated |
| `utils.agent.ThresholdFilter` | `core.agent.ThresholdFilter` | Migrated |
| `utils.agent.get_client()` | `core.agent.get_client()` | Migrated |
| `core.react.React` | `core.react.React` | Migrated |
| `core.action.Action` | `core.action.Action` | Migrated |
| `core.action.action()` | `core.action.action()` | Migrated |
| `core.memory.memory.BasicMemory` | `core.memory.BasicMemory` | Migrated |
| `core.memory.memory.DummyMemory` | `core.memory.DummyMemory` | Migrated |
| `core.memory.memory.MemZeroMemory` | `extras.memory.MemZeroMemory` | Moved to extras |
| `utils.validators.*` | `core.config.*` | Consolidated |
| `utils.parsers.react_parser` | `core.react.react_parser` | Migrated |

## Extras Symbols

| API Before | API After | Notes |
|---|---|---|
| `core.memory.memory.DynamicMemory` | `extras.data` (planned) | Requires duckdb |
| `core.memory.memory.EntityMemory` | `extras.data` (planned) | Requires duckdb + gliner |
| `core.memory.memory.MemZeroMemory` | `extras.memory.MemZeroMemory` | Requires mem0ai |
| `utils.text_metrics.*` | `extras.nlp` (planned) | Requires spacy, bertopic |
| `core.behaviors.*` | `extras.data` (planned) | Heavy dependencies |
