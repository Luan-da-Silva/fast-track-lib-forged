"""Core package of the Kunumi Agent Framework.

This package contains the minimal, dependency-light modules required
to define agents, configure them from YAML, run the ReAct loop, and
manage memory through Protocol-based interfaces.

No module in ``core`` imports from optional add-on sub-packages. The inverse is allowed.
"""

from __future__ import annotations

from kunumi_agent_framework.core.agent import Agent, ToolBox, Worker, WorkingMemory
from kunumi_agent_framework.core.config import (
    AgentValidator,
    ChunkerParamsValidator,
    ChunkingValidator,
    ClientParamsValidator,
    Config,
    MemoryParamsValidator,
    MemoryValidator,
    SummarizerValidator,
    configure,
    get_config,
    get_project_root,
    resolve_conf_path,
    resolve_path,
    resolve_role_path,
)
from kunumi_agent_framework.core.memory import BasicMemory, DummyMemory
from kunumi_agent_framework.core.react import React
from kunumi_agent_framework.core.skills import SkillSpec, ToolBoxProtocol

__all__: list[str] = [
    # config
    "Config",
    "configure",
    "get_config",
    "get_project_root",
    "resolve_conf_path",
    "resolve_path",
    "resolve_role_path",
    # validators
    "AgentValidator",
    "ChunkerParamsValidator",
    "ChunkingValidator",
    "ClientParamsValidator",
    "MemoryParamsValidator",
    "MemoryValidator",
    "SummarizerValidator",
    # agent
    "Agent",
    "ToolBox",
    "Worker",
    "WorkingMemory",
    # memory
    "BasicMemory",
    "DummyMemory",
    # react
    "React",
    # skills
    "SkillSpec",
    "ToolBoxProtocol",
]
