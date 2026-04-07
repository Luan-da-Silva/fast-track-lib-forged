"""Protocol definitions for skills and tool-box interfaces.

This module defines the structural contracts (``typing.Protocol``) that
tool-box and skill implementations must satisfy. Concrete implementations
live in :mod:`kunumi_agent_framework.core.agent` (``ToolBox``) and
optionally in add-on sub-packages.

No I/O, no external imports — pure interface definitions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

__all__: list[str] = ["ToolBoxProtocol", "SkillSpec"]


@dataclass(frozen=True)
class SkillSpec:
    """Immutable specification for a single skill loaded from YAML.

    Attributes
    ----------
    module_path : str
        Dotted Python module path (e.g., ``"my_calculator"``).
    callable_ : str
        Name of the callable inside the module. May contain a dot for
        ``ClassName.method`` notation.
    init_params : dict[str, Any] or None
        Keyword arguments for the class constructor (if *callable_* is
        ``ClassName.method``).
    description : str or None
        Human-readable description of what this skill does.
    """

    module_path: str
    callable_: str
    init_params: dict[str, Any] | None = None
    description: str | None = None


@runtime_checkable
class ToolBoxProtocol(Protocol):
    """Structural protocol that all tool-box variants must satisfy.

    Both :class:`~kunumi_agent_framework.core.agent.ToolBox` and
    ``SemanticToolBox`` (which requires optional add-ons) implement this protocol.
    """

    def query_tool(self, query: str, **kwargs: Any) -> Any:
        """Return the tool(s) relevant for *query*.

        Parameters
        ----------
        query : str
            Natural-language query or task description.
        **kwargs : Any
            Implementation-specific arguments (e.g., ``limit``).

        Returns
        -------
        Any
            An ``aisuite.Tools`` instance, ``None``, or equivalent.
        """
        ...  # pragma: no cover
