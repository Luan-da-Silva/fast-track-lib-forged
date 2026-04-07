"""Configuration loading, validation, and path resolution for the framework.

This module provides:

- :class:`Config` — singleton configuration manager for global defaults
  (LLM model, embedding model, temperature).
- Path-resolution helpers (:func:`resolve_conf_path`, :func:`resolve_role_path`,
  :func:`resolve_path`) that check the user project root first, then fall back
  to the library's built-in ``conf/`` and ``roles/`` directories.
- Pydantic validators for YAML-driven agent configuration.

All environment-specific values are read from environment variables;
see ``.env.example`` for the full list.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Literal

import yaml
from loguru import logger
from pydantic import BaseModel, StrictStr, model_validator

__all__: list[str] = [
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
    # file helpers
    "load_yaml",
    "load_conf_yaml",
    "read_txt_file",
    "check_path",
]

# ---------------------------------------------------------------------------
# Library root (where built-in conf/ and roles/ live)
# ---------------------------------------------------------------------------
LIB_ROOT_FOLDER: Path = Path(__file__).resolve().parent.parent

# User-defined project root (overrides library defaults when set)
_USER_PROJECT_ROOT: Path | None = None


# ---------------------------------------------------------------------------
# Config singleton
# ---------------------------------------------------------------------------
class Config:
    """Singleton configuration manager for global defaults.

    .. note::
       The singleton is accessed via :func:`get_config`. Do **not**
       instantiate directly in application code.

    Attributes
    ----------
    default_llm : str or None
        Default LLM identifier in ``provider:model`` format.
    default_embedding : str or None
        Default embedding model name.
    default_temperature : float
        Default sampling temperature for LLM calls.
    embedding_endpoint : str or None
        Optional HTTP endpoint for remote embeddings.
    """

    # singleton: provides single point of global configuration for the framework
    _instance: Config | None = None

    def __new__(cls) -> Config:
        """Create or return the singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._initialized: bool = True
        self.default_llm: str | None = None
        self.default_embedding: str | None = None
        self.default_temperature: float = 0.7
        self.embedding_endpoint: str | None = None

    def set_default_llm(self, model: str) -> None:
        """Set the default LLM model.

        Parameters
        ----------
        model : str
            Model identifier (e.g., ``"azure:gpt-4.1-mini:2024-12-01-preview"``).
        """
        self.default_llm = model

    def set_default_embedding(
        self, model: str, endpoint: str | None = None
    ) -> None:
        """Set the default embedding model.

        Parameters
        ----------
        model : str
            Model identifier (e.g., ``"all-MiniLM-L6-v2"``).
        endpoint : str or None
            Optional endpoint URL for a custom embedding service.
        """
        self.default_embedding = model
        self.embedding_endpoint = endpoint

    def set_default_temperature(self, temperature: float) -> None:
        """Set the default temperature for LLM calls.

        Parameters
        ----------
        temperature : float
            Temperature value (0–2).
        """
        self.default_temperature = temperature

    def get_llm(self) -> str:
        """Return the configured default LLM or a sensible fallback.

        Returns
        -------
        str
            LLM model identifier.
        """
        return self.default_llm or "anthropic:claude-3-5-sonnet-20241022"

    def get_embedding(self) -> str:
        """Return the configured default embedding model or a fallback.

        Returns
        -------
        str
            Embedding model name.
        """
        return self.default_embedding or "all-MiniLM-L6-v2"

    def get_temperature(self) -> float:
        """Return the configured default temperature.

        Returns
        -------
        float
        """
        return self.default_temperature

    def get_embedding_endpoint(self) -> str | None:
        """Return the configured embedding endpoint, if any.

        Returns
        -------
        str or None
        """
        return self.embedding_endpoint

    def get_embedding_api_token(self) -> str | None:
        """Read the embedding API token from the ``EMBEDDING_API_TOKEN`` env var.

        Returns
        -------
        str or None
        """
        return os.getenv("EMBEDDING_API_TOKEN")


# singleton: single global Config instance shared across the framework
_config = Config()


def get_config() -> Config:
    """Return the singleton :class:`Config` instance.

    Returns
    -------
    Config
    """
    return _config


# ---------------------------------------------------------------------------
# configure() — top-level setup entry point
# ---------------------------------------------------------------------------
def configure(
    project_root: str | Path | None = None,
    default_llm: str | None = None,
    default_embedding: str | None = None,
    embedding_endpoint: str | None = None,
    default_temperature: float | None = None,
) -> None:
    """Configure user project root and global defaults.

    When *project_root* is set the framework looks for ``conf/`` and
    ``roles/`` under that directory first, falling back to the library's
    built-in directories when a file is not found.

    Parameters
    ----------
    project_root : str or Path or None
        Path to the user's project root directory.
    default_llm : str or None
        Default LLM model identifier.
    default_embedding : str or None
        Default embedding model name.
    embedding_endpoint : str or None
        Optional endpoint URL for a custom embedding service.
    default_temperature : float or None
        Default sampling temperature (0–2).
    """
    global _USER_PROJECT_ROOT  # noqa: PLW0603

    if project_root is not None:
        _USER_PROJECT_ROOT = Path(project_root).resolve()
        logger.debug("User project root set to {}", _USER_PROJECT_ROOT)

    if default_llm is not None:
        _config.set_default_llm(default_llm)
    if default_embedding is not None:
        _config.set_default_embedding(default_embedding, embedding_endpoint)
    if default_temperature is not None:
        _config.set_default_temperature(default_temperature)


# ---------------------------------------------------------------------------
# Path resolution
# ---------------------------------------------------------------------------
def get_project_root() -> Path:
    """Return the effective project root.

    Returns the user-configured root if set, otherwise the library root.

    Returns
    -------
    Path
    """
    return _USER_PROJECT_ROOT if _USER_PROJECT_ROOT is not None else LIB_ROOT_FOLDER


def resolve_conf_path(filename: str) -> Path:
    """Resolve a config file path (user-first, then library fallback).

    Parameters
    ----------
    filename : str
        Config file name (e.g., ``"roles.yml"``).

    Returns
    -------
    Path

    Raises
    ------
    FileNotFoundError
        If the file does not exist in either location.
    """
    if _USER_PROJECT_ROOT is not None:
        user_path = _USER_PROJECT_ROOT / "conf" / filename
        if user_path.exists():
            return user_path

    lib_path = LIB_ROOT_FOLDER / "conf" / filename
    if lib_path.exists():
        return lib_path

    user_loc = str(_USER_PROJECT_ROOT / "conf") if _USER_PROJECT_ROOT else "not set"
    raise FileNotFoundError(
        f"Config file '{filename}' not found in user conf ({user_loc}) "
        f"or library conf ({LIB_ROOT_FOLDER / 'conf'})"
    )


def resolve_role_path(relative_path: str | Path) -> Path:
    """Resolve a role file path (user-first, then library fallback).

    Parameters
    ----------
    relative_path : str or Path
        Relative path within ``roles/`` (e.g., ``"chat_roles/smith.txt"``).

    Returns
    -------
    Path

    Raises
    ------
    FileNotFoundError
        If the file does not exist in either location.
    """
    relative_path = Path(relative_path)

    if _USER_PROJECT_ROOT is not None:
        user_path = _USER_PROJECT_ROOT / "roles" / relative_path
        if user_path.exists():
            return user_path

    lib_path = LIB_ROOT_FOLDER / "roles" / relative_path
    if lib_path.exists():
        return lib_path

    user_loc = str(_USER_PROJECT_ROOT / "roles") if _USER_PROJECT_ROOT else "not set"
    raise FileNotFoundError(
        f"Role file '{relative_path}' not found in user roles ({user_loc}) "
        f"or library roles ({LIB_ROOT_FOLDER / 'roles'})"
    )


def resolve_path(relative_path: str | Path) -> Path:
    """Resolve a relative path with user-first lookup.

    Routes paths starting with ``conf/`` or ``roles/`` to the appropriate
    specialised resolver. Other paths are checked against the project root.

    Parameters
    ----------
    relative_path : str or Path
        Relative (or absolute) path to resolve.

    Returns
    -------
    Path

    Raises
    ------
    FileNotFoundError
        If the path does not exist in any searched location.
    """
    relative_path = Path(relative_path)

    if relative_path.is_absolute():
        if relative_path.exists():
            return relative_path
        raise FileNotFoundError(f"Path '{relative_path}' does not exist")

    path_str = str(relative_path)

    if path_str.startswith(("conf/", "conf\\")):
        inner = Path(*relative_path.parts[1:])
        return resolve_conf_path(str(inner))

    if path_str.startswith(("roles/", "roles\\")):
        inner = Path(*relative_path.parts[1:])
        return resolve_role_path(inner)

    if _USER_PROJECT_ROOT is not None:
        user_path = _USER_PROJECT_ROOT / relative_path
        if user_path.exists():
            return user_path

    lib_path = LIB_ROOT_FOLDER / relative_path
    if lib_path.exists():
        return lib_path

    user_loc = str(_USER_PROJECT_ROOT) if _USER_PROJECT_ROOT else "not set"
    raise FileNotFoundError(
        f"Path '{relative_path}' not found in user project ({user_loc}) "
        f"or library ({LIB_ROOT_FOLDER})"
    )


# ---------------------------------------------------------------------------
# File helpers (YAML / TXT)
# ---------------------------------------------------------------------------
_PATH_RE = re.compile(
    r"^(?:"
    r"[A-Za-z]:[\\/]"
    r"|\\\\[^\\/]+[\\/][^\\/]+"
    r"|[\\/]"
    r")?"
    r"(?:(?:\.\.?|[^\s\\/:*?\"<>|]+)[\\/])*"
    r"(?:\.\.?|[^\s\\/:*?\"<>|]+)"
    r"[\\/]?$"
)


def check_path(text: str) -> bool:
    """Return ``True`` if *text* looks like a filesystem path.

    Parameters
    ----------
    text : str
        Candidate string.

    Returns
    -------
    bool
    """
    return bool(_PATH_RE.match(text))


def load_yaml(path: str | Path) -> Any:
    """Load and return parsed YAML from *path*.

    Parameters
    ----------
    path : str or Path
        Filesystem path to a YAML file.

    Returns
    -------
    Any
        Parsed YAML content (usually ``dict`` or ``list``).
    """
    with open(path) as fh:
        return yaml.safe_load(fh)


def load_conf_yaml(filename: str) -> Any:
    """Load a YAML config file using user-first path resolution.

    Parameters
    ----------
    filename : str
        Config file name (e.g., ``"roles.yml"``).

    Returns
    -------
    Any
        Parsed YAML content.
    """
    path = resolve_conf_path(filename)
    return load_yaml(path)


def read_txt_file(
    filepath: str | Path,
    mode: Literal["full", "lines", "stream"] = "full",
    encoding: str = "utf-8",
    errors: str = "strict",
) -> str | list[str] | Iterator[str]:
    """Read a text file and return its contents.

    Parameters
    ----------
    filepath : str or Path
        Path to the text file.
    mode : {'full', 'lines', 'stream'}
        * ``'full'``  — entire content as a single string.
        * ``'lines'`` — list of lines.
        * ``'stream'``— generator yielding lines.
    encoding : str
        File encoding (default ``utf-8``).
    errors : str
        How to handle encoding errors.

    Returns
    -------
    str or list[str] or Iterator[str]

    Raises
    ------
    FileNotFoundError
        If *filepath* does not exist.
    ValueError
        If *mode* is invalid.
    """
    path = Path(filepath)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {path}")

    if mode == "full":
        return path.read_text(encoding=encoding, errors=errors)
    if mode == "lines":
        return path.read_text(encoding=encoding, errors=errors).splitlines(keepends=True)
    if mode == "stream":

        def _line_generator() -> Iterator[str]:
            with path.open("r", encoding=encoding, errors=errors) as f:
                yield from f

        return _line_generator()

    raise ValueError("mode must be 'full', 'lines', or 'stream'")


# ---------------------------------------------------------------------------
# Pydantic Validators (YAML config boundary)
# ---------------------------------------------------------------------------
class MemoryParamsValidator(BaseModel):
    """Validator for memory parameters.

    Attributes
    ----------
    window_size : int or None
        Sliding-window size (``None`` = unlimited).
    token_limit : int
        Maximum token budget for context.
    """

    window_size: int | None = None
    token_limit: int = 108_000


class ChunkerParamsValidator(BaseModel):
    """Validator for chunker parameters.

    Attributes
    ----------
    chunk_size : int
        Number of sentences per chunk.
    chunk_overlap : int
        Overlap between consecutive chunks.
    min_sentences_per_chunk : int
        Minimum sentences in a chunk.
    """

    chunk_size: int = 64
    chunk_overlap: int = 32
    min_sentences_per_chunk: int = 1


class MemoryValidator(BaseModel):
    """Validator for the ``memory`` section of an agent YAML spec.

    Attributes
    ----------
    enable : bool
        Whether memory is enabled.
    type_ : str
        Memory backend type (``dynamic``, ``entity``, ``memzero``, etc.).
    contextual : bool
        Enable semantic/hybrid search.
    embedding_model : str or None
        Embedding model name.
    memory_params : MemoryParamsValidator
        Nested memory parameters.
    """

    enable: bool = True
    type_: str = "dynamic"
    contextual: bool = False
    embedding_model: str | None = "all-MiniLM-L6-v2"
    memory_params: MemoryParamsValidator = MemoryParamsValidator()


class ChunkingValidator(BaseModel):
    """Validator for chunking configuration.

    Attributes
    ----------
    chunker : str
        Chunker class name (e.g., ``sentencechunker``).
    chunker_params : ChunkerParamsValidator
        Nested chunker parameters.
    """

    chunker: StrictStr = "sentencechunker"
    chunker_params: ChunkerParamsValidator = ChunkerParamsValidator()


class SummarizerValidator(BaseModel):
    """Validator for summariser configuration.

    Attributes
    ----------
    min_interactions : int
        Minimum interactions before summarisation triggers.
    padding : float
        Fraction of context to summarise (0–1).
    enable : bool
        Whether summarisation is enabled.
    """

    min_interactions: int = sys.maxsize
    padding: float = 0
    enable: bool = False

    @model_validator(mode="after")
    def _check_padding_range(self) -> SummarizerValidator:
        if self.padding < 0 or self.padding > 1:
            raise ValueError("Padding must be a number between 0 and 1")
        return self


class ClientParamsValidator(BaseModel):
    """Validator for LLM client parameters.

    Attributes
    ----------
    model : str
        LLM identifier in ``provider:model`` format.
    temperature : float
        Sampling temperature (0–2).
    """

    model: StrictStr = "azure:gpt-4.1-mini:2024-12-01-preview"
    temperature: float = 0.7

    @model_validator(mode="after")
    def _check_consistency(self) -> ClientParamsValidator:
        if self.temperature < 0 or self.temperature > 2:
            raise ValueError("Invalid temperature value; must be between 0 and 2")
        if not re.match(r"^[a-zA-Z0-9_-]+:.+$", self.model):
            raise ValueError(
                "Invalid model format. Expected provider:model "
                "(e.g., azure:gpt-4.1-mini:2024-12-01-preview)"
            )
        return self


class AgentValidator(BaseModel):
    """Top-level validator for an agent YAML specification.

    Attributes
    ----------
    memory : MemoryValidator
        Memory configuration.
    summarizer : SummarizerValidator
        Summariser configuration.
    chunking : ChunkingValidator
        Chunking configuration.
    client_params : ClientParamsValidator
        LLM client parameters.
    role : str
        System prompt or path to a role text file.
    skills : list[str]
        Skill names to load from the skills registry.
    """

    memory: MemoryValidator = MemoryValidator()
    summarizer: SummarizerValidator = SummarizerValidator()
    chunking: ChunkingValidator = ChunkingValidator()
    client_params: ClientParamsValidator = ClientParamsValidator()
    role: StrictStr = "Your role is to be an all-purpose chatbot"
    skills: list[str] = []
