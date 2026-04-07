"""Mem0-based memory adapter.

This module isolates the ``mem0ai`` dependency from the core package.
It provides :class:`MemZeroMemory`, a :class:`BasicMemory` implementation
backed by the Mem0 library.
"""

from __future__ import annotations

from typing import Any

from loguru import logger

from kunumi_agent_framework.core.memory import BasicMemory

__all__: list[str] = ["MemZeroMemory"]


class MemZeroMemory(BasicMemory):
    """Memory backend using the ``mem0ai`` library.

    Requires the ``[memory]`` extras group::

        pip install kunumi-agent-framework[memory]

    Parameters
    ----------
    **kwargs : Any
        Passed to ``mem0.Memory()`` constructor.
    """

    def __init__(self, **kwargs: Any) -> None:
        try:
            from mem0 import Memory
        except ImportError:
            logger.error("mem0ai is required for MemZeroMemory")
            raise ImportError(
                "mem0ai is required for MemZeroMemory. "
                "Install it with: pip install kunumi-agent-framework[memory]"
            ) from None
        logger.debug("Initialising MemZeroMemory")
        self.memory = Memory()

    def upsert(self, **kwargs: Any) -> None:
        """Insert a memory entry via mem0.

        Parameters
        ----------
        **kwargs : Any
            Must include ``role`` and ``content``.
        """
        role: str = kwargs.get("role", "user")
        content: str = kwargs.get("content", "")
        logger.debug("MemZeroMemory.upsert role={}", role)
        self.memory.add([{"role": role, "content": content}], user_id=role)

    def retrieve(self, **kwargs: Any) -> list[dict[str, str]]:
        """Search mem0 for relevant memories.

        Parameters
        ----------
        **kwargs : Any
            Expects ``context`` (str) and optionally ``limit`` (int).

        Returns
        -------
        list[dict[str, str]]
            Message dicts with ``role`` and ``content``.
        """
        context: str = kwargs.get("context", "Hi")
        limit: int = kwargs.get("limit", 10)
        logger.debug("MemZeroMemory.retrieve context='{}' limit={}", context[:40], limit)

        user_results = self.memory.search(query=context, user_id="user", limit=limit)
        assistant_results = self.memory.search(query=context, user_id="assistant", limit=limit)

        messages: list[dict[str, str]] = []
        for entry in user_results.get("results", []):
            if entry.get("user_id") == "user":
                messages.append({"role": "user", "content": entry["memory"]})
        for entry in assistant_results.get("results", []):
            if entry.get("user_id") == "assistant":
                messages.append({"role": "assistant", "content": entry["memory"]})

        logger.info("MemZeroMemory.retrieve returned {} messages", len(messages))
        return messages

    def delete(self, **kwargs: Any) -> None:
        """Delete memory entries (no-op placeholder).

        Parameters
        ----------
        **kwargs : Any
            Ignored.
        """
        logger.debug("MemZeroMemory.delete called (no-op)")
