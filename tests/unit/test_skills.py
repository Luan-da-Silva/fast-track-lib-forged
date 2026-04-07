"""Unit tests for kunumi_agent_framework.core.skills."""

from __future__ import annotations

from typing import Any

import pytest

from kunumi_agent_framework.core.skills import SkillSpec, ToolBoxProtocol


class TestSkillSpec:
    """Tests for the SkillSpec dataclass."""

    def test_creation_minimal(self) -> None:
        """SkillSpec with required fields only."""
        spec = SkillSpec(module_path="my_module", callable_="my_func")
        assert spec.module_path == "my_module"
        assert spec.callable_ == "my_func"
        assert spec.init_params is None
        assert spec.description is None

    def test_creation_full(self) -> None:
        """SkillSpec with all fields."""
        spec = SkillSpec(
            module_path="my_module",
            callable_="MyClass.method",
            init_params={"param": 42},
            description="Does something useful",
        )
        assert spec.init_params == {"param": 42}
        assert spec.description == "Does something useful"

    def test_frozen(self) -> None:
        """SkillSpec is frozen (immutable)."""
        spec = SkillSpec(module_path="m", callable_="f")
        with pytest.raises(AttributeError):
            spec.module_path = "other"  # type: ignore[misc]


class TestToolBoxProtocol:
    """Tests for the ToolBoxProtocol."""

    def test_structural_match(self) -> None:
        """A class with query_tool satisfies the protocol."""

        class MyToolBox:
            def query_tool(self, query: str, **kwargs: Any) -> Any:
                return None

        assert isinstance(MyToolBox(), ToolBoxProtocol)

    def test_structural_no_match(self) -> None:
        """A class without query_tool does not satisfy the protocol."""

        class NotAToolBox:
            def other_method(self) -> None:
                pass

        assert not isinstance(NotAToolBox(), ToolBoxProtocol)
