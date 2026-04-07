"""Integration tests to exercise cross-module boundaries for coverage."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from kunumi_agent_framework.core.action import action
from kunumi_agent_framework.core.agent import (
    Agent,
    ThompsonBandit,
    ThresholdFilter,
    ToolBandit,
    WorkingMemory,
    build_prototype,
    prepare_lrm_config,
    serialization_checker,
)
from kunumi_agent_framework.core.config import (
    ChunkingValidator,
    ClientParamsValidator,
    MemoryValidator,
    SummarizerValidator,
    check_path,
    configure,
    get_config,
    load_yaml,
    read_txt_file,
    resolve_conf_path,
    resolve_path,
    resolve_role_path,
)


class TestConfigSingletonIntegration:
    """Exercise Config singleton getters/setters across module boundaries."""

    def test_config_defaults(self) -> None:
        """Config get_llm/get_embedding/get_temperature return defaults."""
        cfg = get_config()
        llm = cfg.get_llm()
        emb = cfg.get_embedding()
        temp = cfg.get_temperature()
        assert isinstance(llm, str)
        assert isinstance(emb, str)
        assert isinstance(temp, float)

    def test_config_set_and_get_llm(self) -> None:
        """Setting default_llm is reflected in get_llm."""
        cfg = get_config()
        old = cfg.default_llm
        cfg.set_default_llm("test:model-x")
        assert cfg.get_llm() == "test:model-x"
        cfg.default_llm = old  # restore

    def test_config_set_and_get_embedding(self) -> None:
        """Setting default_embedding + endpoint is reflected in getters."""
        cfg = get_config()
        old_emb, old_ep = cfg.default_embedding, cfg.embedding_endpoint
        cfg.set_default_embedding("test-embed", "http://localhost:1234")
        assert cfg.get_embedding() == "test-embed"
        assert cfg.get_embedding_endpoint() == "http://localhost:1234"
        cfg.default_embedding, cfg.embedding_endpoint = old_emb, old_ep

    def test_config_set_and_get_temperature(self) -> None:
        """Setting temperature is reflected in get_temperature."""
        cfg = get_config()
        old = cfg.default_temperature
        cfg.set_default_temperature(0.42)
        assert cfg.get_temperature() == 0.42
        cfg.default_temperature = old

    def test_config_embedding_api_token(self) -> None:
        """get_embedding_api_token reads from env var."""
        cfg = get_config()
        with patch.dict(os.environ, {"EMBEDDING_API_TOKEN": "tok123"}):
            assert cfg.get_embedding_api_token() == "tok123"

    def test_configure_sets_all_params(self) -> None:
        """configure() sets LLM, embedding, and temperature."""
        cfg = get_config()
        old_llm = cfg.default_llm
        old_emb = cfg.default_embedding
        old_temp = cfg.default_temperature

        with tempfile.TemporaryDirectory() as tmp:
            configure(
                project_root=tmp,
                default_llm="test:llm",
                default_embedding="test-emb",
                embedding_endpoint="http://test",
                default_temperature=0.99,
            )
            assert cfg.get_llm() == "test:llm"
            assert cfg.get_embedding() == "test-emb"
            assert cfg.get_temperature() == 0.99

        # restore
        cfg.default_llm = old_llm
        cfg.default_embedding = old_emb
        cfg.default_temperature = old_temp


class TestPathResolutionIntegration:
    """Exercise path resolution across config + filesystem."""

    def test_resolve_path_absolute(self) -> None:
        """resolve_path with absolute path returns it if it exists."""
        with tempfile.NamedTemporaryFile(suffix=".txt") as f:
            p = resolve_path(f.name)
            assert p == Path(f.name)

    def test_resolve_path_absolute_missing(self) -> None:
        """resolve_path raises for non-existent absolute path."""
        with pytest.raises(FileNotFoundError):
            resolve_path("/nonexistent/path/xyz.txt")

    def test_resolve_conf_path_missing(self) -> None:
        """resolve_conf_path raises for missing file."""
        with pytest.raises(FileNotFoundError):
            resolve_conf_path("nonexistent_file_xyz.yml")

    def test_resolve_role_path_missing(self) -> None:
        """resolve_role_path raises for missing file."""
        with pytest.raises(FileNotFoundError):
            resolve_role_path("nonexistent_role_xyz.txt")

    def test_check_path_valid(self) -> None:
        """check_path returns True for path-like string."""
        assert check_path("/some/path/file.txt") is True

    def test_check_path_invalid(self) -> None:
        """check_path returns False for non-path string."""
        assert check_path("just some text") is False

    def test_load_yaml_valid(self) -> None:
        """load_yaml reads a YAML file."""
        with tempfile.NamedTemporaryFile(suffix=".yml", mode="w", delete=False) as f:
            f.write("key: value\n")
            f.flush()
            data = load_yaml(Path(f.name))
            assert data == {"key": "value"}
        os.unlink(f.name)

    def test_read_txt_file(self) -> None:
        """read_txt_file returns file contents."""
        with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False) as f:
            f.write("hello world")
            f.flush()
            content = read_txt_file(Path(f.name))
            assert content == "hello world"
        os.unlink(f.name)


class TestValidatorCrossModule:
    """Validators produce data usable by other modules."""

    def test_client_params_validator(self) -> None:
        """ClientParamsValidator produces valid dict for Agent."""
        v = ClientParamsValidator(model="openai:gpt-4", temperature=0.3)
        d = v.model_dump()
        assert d["model"] == "openai:gpt-4"
        assert d["temperature"] == 0.3

    def test_memory_validator(self) -> None:
        """MemoryValidator produces config for memory setup."""
        v = MemoryValidator(enable=True)
        assert v.enable is True

    def test_summarizer_validator(self) -> None:
        """SummarizerValidator produces valid config."""
        v = SummarizerValidator(enable=True, padding=0.5)
        assert v.enable is True
        assert v.padding == 0.5

    def test_chunking_validator(self) -> None:
        """ChunkingValidator produces valid config."""
        v = ChunkingValidator(chunker="sentencechunker")
        assert v.chunker == "sentencechunker"


class TestActionDecoIntegration:
    """Action decorator used in integration scenario."""

    def test_decorated_action_with_board(self) -> None:
        """Decorated action processes blackboard correctly."""
        from dataclasses import dataclass

        @dataclass
        class BB:
            x: int = 5
            result: int = 0

        @action(inputs=["x"], outputs=["result"])
        def triple(x: int) -> int:
            return x * 3

        bb = BB(x=7)
        node = triple(bb)
        node.update()
        assert bb.result == 21


class TestSerializationAndPrototype:
    """serialization_checker and build_prototype cross-module."""

    def test_serialization_checker_true(self) -> None:
        """Simple objects pass serialization check."""
        assert serialization_checker({"a": 1, "b": [2, 3]}) is True

    def test_serialization_checker_false(self) -> None:
        """Lambda objects fail serialization check."""
        assert serialization_checker(lambda: None) is False

    def test_build_prototype_agent(self) -> None:
        """build_prototype clones an Agent-like object."""
        mock_toolbox = MagicMock()
        mock_toolbox.functions = {}
        mock_toolbox._callables = {}
        mock_toolbox.tools = None
        mock_toolbox.top_score.return_value = 1.0
        mock_toolbox.query_tool.return_value = None

        agent = Agent(
            role="Test",
            client_params={"model": "test:model", "temperature": 0.5},
        )
        clone = build_prototype(agent)
        assert clone is not agent
        assert clone.role == agent.role


class TestBanditIntegration:
    """Bandit classes working together with Agent."""

    def test_threshold_filter(self) -> None:
        """ThresholdFilter decides based on score vs threshold."""
        filt = ThresholdFilter(threshold=0.5)
        assert filt.should_call(0.8) is True
        assert filt.should_call(0.2) is False

    def test_tool_bandit_integration_cycle(self) -> None:
        """ToolBandit update + should_call cycle."""
        bandit = ToolBandit(n_buckets=5)
        for _ in range(20):
            bandit.update(0.7, True)
        # After many successes, should call for high scores
        assert bandit.should_call(0.7) is True

    def test_thompson_bandit_cycle(self) -> None:
        """ThompsonBandit update + should_call cycle."""
        bandit = ThompsonBandit(n_buckets=5)
        for _ in range(20):
            bandit.update(0.8, True)
        assert isinstance(bandit.should_call(0.8), bool)


class TestWorkingMemoryIntegration:
    """WorkingMemory used across Agent boundary."""

    def test_working_memory_round_trip(self) -> None:
        """WorkingMemory stores and retrieves messages."""
        wm = WorkingMemory(messages=[{"role": "user", "content": "Hello"}])
        wm.append({"role": "assistant", "content": "Hi there"})
        assert len(wm.messages) == 2
        assert wm.messages[0]["role"] == "user"
        assert wm.messages[1]["role"] == "assistant"

    def test_working_memory_deep_copy(self) -> None:
        """WorkingMemory deep-copies initial messages."""
        original = [{"role": "user", "content": "test"}]
        wm = WorkingMemory(messages=original)
        wm.append({"role": "assistant", "content": "reply"})
        assert len(original) == 1  # original not modified


class TestExtrasStubImport:
    """Exercise extras stubs to cover their __init__.py."""

    def test_import_extras_data(self) -> None:
        """Extras data package imports without error."""
        import kunumi_agent_framework.extras.data  # noqa: F401

    def test_import_extras_nlp(self) -> None:
        """Extras nlp package imports without error."""
        import kunumi_agent_framework.extras.nlp  # noqa: F401

    def test_import_extras_docs(self) -> None:
        """Extras docs_processing package imports without error."""
        import kunumi_agent_framework.extras.docs_processing  # noqa: F401

    def test_import_extras_bigdata(self) -> None:
        """Extras big_data package imports without error."""
        import kunumi_agent_framework.extras.big_data  # noqa: F401

    def test_import_extras_root(self) -> None:
        """Extras root package imports without error."""
        import kunumi_agent_framework.extras  # noqa: F401


class TestPrepareLrmConfigIntegration:
    """prepare_lrm_config used with realistic model strings."""

    def test_o1_model_strips_params(self) -> None:
        """o1 model string strips temperature."""
        config = {"model": "azure:o1:2024-01-01", "temperature": 0.7}
        result = prepare_lrm_config(config)
        assert "temperature" not in result

    def test_normal_model_keeps_params(self) -> None:
        """Normal model keeps temperature."""
        config = {"model": "openai:gpt-4o", "temperature": 0.5}
        result = prepare_lrm_config(config)
        assert result["temperature"] == 0.5
