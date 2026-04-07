"""Unit tests for kunumi_agent_framework.core.config."""

from __future__ import annotations

from pathlib import Path

import pytest

from kunumi_agent_framework.core.config import (
    AgentValidator,
    ChunkerParamsValidator,
    ChunkingValidator,
    ClientParamsValidator,
    Config,
    MemoryParamsValidator,
    MemoryValidator,
    SummarizerValidator,
    check_path,
    configure,
    get_config,
    get_project_root,
    load_yaml,
    read_txt_file,
    resolve_conf_path,
    resolve_path,
    resolve_role_path,
)

# ── Config singleton ──────────────────────────────────────────────────────


class TestConfig:
    """Tests for the Config singleton."""

    def test_singleton_identity(self) -> None:
        """Config() always returns the same instance."""
        a = Config()
        b = Config()
        assert a is b

    def test_default_values(self) -> None:
        """Default values are sensible."""
        cfg = get_config()
        assert cfg.get_temperature() == 0.7 or isinstance(cfg.get_temperature(), float)
        assert isinstance(cfg.get_llm(), str)
        assert isinstance(cfg.get_embedding(), str)

    def test_set_and_get_llm(self) -> None:
        """set_default_llm updates get_llm."""
        cfg = get_config()
        original = cfg.default_llm
        cfg.set_default_llm("test:model")
        assert cfg.get_llm() == "test:model"
        cfg.default_llm = original  # restore

    def test_set_and_get_embedding(self) -> None:
        """set_default_embedding updates get_embedding and endpoint."""
        cfg = get_config()
        original_emb = cfg.default_embedding
        original_ep = cfg.embedding_endpoint
        cfg.set_default_embedding("test-embed", "http://example.com/embed")
        assert cfg.get_embedding() == "test-embed"
        assert cfg.get_embedding_endpoint() == "http://example.com/embed"
        cfg.default_embedding = original_emb
        cfg.embedding_endpoint = original_ep

    def test_set_and_get_temperature(self) -> None:
        """set_default_temperature updates get_temperature."""
        cfg = get_config()
        original = cfg.default_temperature
        cfg.set_default_temperature(0.42)
        assert cfg.get_temperature() == 0.42
        cfg.default_temperature = original

    def test_get_embedding_api_token_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """get_embedding_api_token reads from environment."""
        monkeypatch.setenv("EMBEDDING_API_TOKEN", "test-token-123")
        cfg = get_config()
        assert cfg.get_embedding_api_token() == "test-token-123"

    def test_get_embedding_api_token_missing(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """get_embedding_api_token returns None when env var is missing."""
        monkeypatch.delenv("EMBEDDING_API_TOKEN", raising=False)
        cfg = get_config()
        assert cfg.get_embedding_api_token() is None


# ── configure() ───────────────────────────────────────────────────────────


class TestConfigure:
    """Tests for the top-level configure() function."""

    def test_configure_project_root(self, tmp_project: Path) -> None:
        """configure() sets the user project root."""
        import kunumi_agent_framework.core.config as cfg_mod

        original = cfg_mod._USER_PROJECT_ROOT
        configure(project_root=str(tmp_project))
        assert get_project_root() == tmp_project
        cfg_mod._USER_PROJECT_ROOT = original

    def test_configure_llm(self) -> None:
        """configure(default_llm=...) updates the config."""
        cfg = get_config()
        original = cfg.default_llm
        configure(default_llm="test:configure-model")
        assert cfg.get_llm() == "test:configure-model"
        cfg.default_llm = original


# ── Path resolution ───────────────────────────────────────────────────────


class TestPathResolution:
    """Tests for resolve_conf_path, resolve_role_path, resolve_path."""

    def test_resolve_conf_path_user_first(self, tmp_project: Path) -> None:
        """User conf/ is checked before library conf/."""
        import kunumi_agent_framework.core.config as cfg_mod

        original = cfg_mod._USER_PROJECT_ROOT
        (tmp_project / "conf" / "test_resolve.yml").write_text("ok: true")
        cfg_mod._USER_PROJECT_ROOT = tmp_project
        result = resolve_conf_path("test_resolve.yml")
        assert result == tmp_project / "conf" / "test_resolve.yml"
        cfg_mod._USER_PROJECT_ROOT = original

    def test_resolve_conf_path_not_found(self) -> None:
        """FileNotFoundError when file doesn't exist anywhere."""
        with pytest.raises(FileNotFoundError):
            resolve_conf_path("nonexistent_file_xyz.yml")

    def test_resolve_role_path_not_found(self) -> None:
        """FileNotFoundError for missing role files."""
        with pytest.raises(FileNotFoundError):
            resolve_role_path("nonexistent_role.txt")

    def test_resolve_path_absolute(self, sample_txt_file: Path) -> None:
        """resolve_path with absolute path returns it directly."""
        result = resolve_path(sample_txt_file)
        assert result == sample_txt_file

    def test_resolve_path_absolute_not_found(self) -> None:
        """resolve_path with non-existent absolute path raises."""
        with pytest.raises(FileNotFoundError):
            resolve_path(Path("/nonexistent/path/abc123.txt"))

    def test_resolve_path_conf_prefix(self, tmp_project: Path) -> None:
        """resolve_path routes conf/ prefixed paths to resolve_conf_path."""
        import kunumi_agent_framework.core.config as cfg_mod

        original = cfg_mod._USER_PROJECT_ROOT
        (tmp_project / "conf" / "routed.yml").write_text("x: 1")
        cfg_mod._USER_PROJECT_ROOT = tmp_project
        result = resolve_path("conf/routed.yml")
        assert result.name == "routed.yml"
        cfg_mod._USER_PROJECT_ROOT = original


# ── File helpers ──────────────────────────────────────────────────────────


class TestFileHelpers:
    """Tests for check_path, load_yaml, read_txt_file."""

    def test_check_path_valid_unix(self) -> None:
        """Unix-style paths are detected."""
        assert check_path("/etc/config.yml") is True
        assert check_path("conf/roles.yml") is True
        assert check_path("relative/path") is True

    def test_check_path_invalid(self) -> None:
        """Strings with spaces that don't look like paths are rejected."""
        assert check_path("this is a sentence with spaces") is False
        assert check_path("") is False

    def test_load_yaml(self, sample_yaml_file: Path) -> None:
        """load_yaml correctly parses a YAML file."""
        data = load_yaml(sample_yaml_file)
        assert data["key"] == "value"
        assert data["nested"]["a"] == 1

    def test_read_txt_file_full(self, sample_txt_file: Path) -> None:
        """read_txt_file in 'full' mode returns a single string."""
        content = read_txt_file(sample_txt_file, mode="full")
        assert isinstance(content, str)
        assert "line one" in content

    def test_read_txt_file_lines(self, sample_txt_file: Path) -> None:
        """read_txt_file in 'lines' mode returns a list."""
        lines = read_txt_file(sample_txt_file, mode="lines")
        assert isinstance(lines, list)
        assert len(lines) == 3

    def test_read_txt_file_stream(self, sample_txt_file: Path) -> None:
        """read_txt_file in 'stream' mode returns a generator."""
        stream = read_txt_file(sample_txt_file, mode="stream")
        lines = list(stream)
        assert len(lines) == 3

    def test_read_txt_file_not_found(self) -> None:
        """read_txt_file raises FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError):
            read_txt_file("/nonexistent/file.txt")

    def test_read_txt_file_invalid_mode(self, sample_txt_file: Path) -> None:
        """read_txt_file raises ValueError for invalid mode."""
        with pytest.raises(ValueError, match="mode must be"):
            read_txt_file(sample_txt_file, mode="invalid")  # type: ignore[arg-type]


# ── Pydantic Validators ──────────────────────────────────────────────────


class TestValidators:
    """Tests for Pydantic validators."""

    def test_memory_params_defaults(self) -> None:
        """MemoryParamsValidator has correct defaults."""
        v = MemoryParamsValidator()
        assert v.window_size is None
        assert v.token_limit == 108_000

    def test_chunker_params_defaults(self) -> None:
        """ChunkerParamsValidator has correct defaults."""
        v = ChunkerParamsValidator()
        assert v.chunk_size == 64
        assert v.chunk_overlap == 32
        assert v.min_sentences_per_chunk == 1

    def test_memory_validator_defaults(self) -> None:
        """MemoryValidator has correct defaults."""
        v = MemoryValidator()
        assert v.enable is True
        assert v.type_ == "dynamic"
        assert v.contextual is False

    def test_chunking_validator_defaults(self) -> None:
        """ChunkingValidator has correct defaults."""
        v = ChunkingValidator()
        assert v.chunker == "sentencechunker"

    def test_summarizer_validator_defaults(self) -> None:
        """SummarizerValidator has correct defaults."""
        v = SummarizerValidator()
        assert v.enable is False
        assert v.padding == 0

    def test_summarizer_validator_invalid_padding(self) -> None:
        """SummarizerValidator rejects padding outside [0, 1]."""
        with pytest.raises(ValueError, match="[Pp]adding"):
            SummarizerValidator(padding=1.5)
        with pytest.raises(ValueError, match="[Pp]adding"):
            SummarizerValidator(padding=-0.1)

    def test_client_params_defaults(self) -> None:
        """ClientParamsValidator has correct defaults."""
        v = ClientParamsValidator()
        assert v.temperature == 0.7
        assert ":" in v.model

    def test_client_params_invalid_temperature(self) -> None:
        """ClientParamsValidator rejects temperature outside [0, 2]."""
        with pytest.raises(ValueError, match="[Tt]emperature"):
            ClientParamsValidator(temperature=3.0)

    def test_client_params_invalid_model_format(self) -> None:
        """ClientParamsValidator rejects model without provider: prefix."""
        with pytest.raises(ValueError, match="[Ii]nvalid model"):
            ClientParamsValidator(model="no-colon-model")

    def test_agent_validator_defaults(self) -> None:
        """AgentValidator assembles all sub-validators."""
        v = AgentValidator()
        assert v.memory.enable is True
        assert v.summarizer.enable is False
        assert v.client_params.temperature == 0.7
        assert isinstance(v.skills, list)

    def test_agent_validator_custom(self) -> None:
        """AgentValidator accepts custom configuration."""
        v = AgentValidator(
            role="Custom role",
            skills=["search", "calculate"],
            client_params={"model": "openai:gpt-4", "temperature": 0.3},
        )
        assert v.role == "Custom role"
        assert len(v.skills) == 2
        assert v.client_params.temperature == 0.3

    def test_agent_validator_invalid_nested(self) -> None:
        """AgentValidator propagates nested validation errors."""
        with pytest.raises(ValueError):
            AgentValidator(
                client_params={"model": "invalid", "temperature": 0.5}
            )
