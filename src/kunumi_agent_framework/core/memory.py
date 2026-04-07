"""Memory Protocol and base implementations for the agent framework.

This module defines the abstract :class:`BasicMemory` contract and the
no-op :class:`DummyMemory` implementation. Concrete backends (DynamicMemory,
EntityMemory, etc.) live in optional add-on sub-packages or are loaded
dynamically by the factory.

No I/O, no heavy dependencies — only the abstract contract and a trivial
concrete implementation reside in this module.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

__all__: list[str] = ["BasicMemory", "DummyMemory"]


class BasicMemory(ABC):
    """Abstract base class for all memory backends.

    Every memory implementation must provide ``upsert``, ``delete``, and
    ``retrieve`` operations.  The framework calls these methods during the
    agent answer loop.
    """

    @abstractmethod
    def upsert(self, **kwargs: Any) -> None:
        """Insert or update a memory entry.

        Parameters
        ----------
        **kwargs : Any
            Backend-specific arguments (typically ``role``, ``content``).
        """

    @abstractmethod
    def delete(self, **kwargs: Any) -> None:
        """Delete memory entries.

        Parameters
        ----------
        **kwargs : Any
            Backend-specific arguments.
        """

    @abstractmethod
    def retrieve(self, **kwargs: Any) -> list[dict[str, str]]:
        """Retrieve memory entries relevant to the current context.

        Parameters
        ----------
        **kwargs : Any
            Backend-specific arguments (typically ``context``).

        Returns
        -------
        list[dict[str, str]]
            List of message dicts with ``role`` and ``content`` keys.
        """


class DummyMemory(BasicMemory):
    """No-op memory backend.

    Used when memory is disabled.  All operations are silent no-ops,
    and ``retrieve`` always returns an empty list.
    """

    def __init__(self, **kwargs: Any) -> None:
        """Initialise DummyMemory (accepts and ignores all kwargs)."""

    def upsert(self, **kwargs: Any) -> None:
        """No-op upsert."""

    def delete(self, **kwargs: Any) -> None:
        """No-op delete."""

    def retrieve(self, **kwargs: Any) -> list[dict[str, str]]:
        """Return an empty list.

        Returns
        -------
        list[dict[str, str]]
            Always ``[]``.
        """
        return []
