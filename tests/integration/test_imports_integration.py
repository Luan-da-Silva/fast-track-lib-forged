"""Integration tests verifying module import boundaries."""

from __future__ import annotations


class TestCoreImports:
    """Verify core modules import without extras."""

    def test_import_package_root(self) -> None:
        """Package root imports cleanly."""
        import kunumi_agent_framework

        assert hasattr(kunumi_agent_framework, "configure")
        assert hasattr(kunumi_agent_framework, "get_config")

    def test_import_core(self) -> None:
        """Core sub-package imports cleanly."""
        from kunumi_agent_framework.core import Agent, DummyMemory, React

        assert Agent is not None
        assert DummyMemory is not None
        assert React is not None

    def test_import_config(self) -> None:
        """Config module imports cleanly."""
        from kunumi_agent_framework.core.config import (
            AgentValidator,
            Config,
            configure,
        )

        assert Config is not None
        assert configure is not None
        assert AgentValidator is not None

    def test_import_memory(self) -> None:
        """Memory module imports cleanly."""
        from kunumi_agent_framework.core.memory import BasicMemory, DummyMemory

        assert BasicMemory is not None
        assert DummyMemory is not None

    def test_import_skills(self) -> None:
        """Skills module imports cleanly."""
        from kunumi_agent_framework.core.skills import SkillSpec, ToolBoxProtocol

        assert SkillSpec is not None
        assert ToolBoxProtocol is not None

    def test_import_agent(self) -> None:
        """Agent module imports cleanly."""
        from kunumi_agent_framework.core.agent import (
            Agent,
            BucketStats,
            ThompsonBandit,
            ThresholdFilter,
            ToolBandit,
            ToolBox,
            Worker,
            WorkingMemory,
        )

        assert all(
            cls is not None
            for cls in [Agent, BucketStats, ThompsonBandit, ThresholdFilter, ToolBandit, ToolBox, Worker, WorkingMemory]
        )

    def test_import_react(self) -> None:
        """React module imports cleanly."""
        from kunumi_agent_framework.core.react import ANSWER_RX, React, react_parser

        assert React is not None
        assert react_parser is not None
        assert ANSWER_RX is not None

    def test_import_logging(self) -> None:
        """Logging module imports cleanly."""
        from kunumi_agent_framework._logging import logger, setup_logging

        assert logger is not None
        assert setup_logging is not None


class TestCoreExtrasIsolation:
    """Verify core does not import from extras."""

    def test_no_extras_in_core_config(self) -> None:
        """core.config has no extras imports."""
        import kunumi_agent_framework.core.config as mod

        source = open(mod.__file__).read()  # type: ignore[arg-type]
        assert "extras" not in source

    def test_no_extras_in_core_memory(self) -> None:
        """core.memory has no extras imports."""
        import kunumi_agent_framework.core.memory as mod

        source = open(mod.__file__).read()  # type: ignore[arg-type]
        assert "extras" not in source

    def test_no_extras_in_core_skills(self) -> None:
        """core.skills has no extras imports."""
        import kunumi_agent_framework.core.skills as mod

        source = open(mod.__file__).read()  # type: ignore[arg-type]
        assert "extras" not in source

    def test_no_langchain_in_core(self) -> None:
        """No langchain imports in core modules."""
        import kunumi_agent_framework.core.config as cfg
        import kunumi_agent_framework.core.memory as mem
        import kunumi_agent_framework.core.skills as skills

        for mod in [cfg, mem, skills]:
            source = open(mod.__file__).read()  # type: ignore[arg-type]
            assert "langchain" not in source
            assert "mem0ai" not in source
