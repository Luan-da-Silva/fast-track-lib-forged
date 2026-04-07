"""Memory extras — mem0ai, neo4j, langchain-neo4j integrations.

Install with::

    pip install kunumi-agent-framework[memory]
"""

__all__: list[str] = ["MemZeroMemory"]


def __getattr__(name: str) -> object:
    """Lazy-import MemZeroMemory to avoid pulling in mem0ai at import time."""
    if name == "MemZeroMemory":
        from kunumi_agent_framework.extras.memory.mem0 import MemZeroMemory

        return MemZeroMemory
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
