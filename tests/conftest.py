"""Shared fixtures for the test suite."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture()
def tmp_project(tmp_path: Path) -> Path:
    """Create a temporary project directory with conf/ and roles/ subdirs."""
    conf_dir = tmp_path / "conf"
    conf_dir.mkdir()
    roles_dir = tmp_path / "roles"
    roles_dir.mkdir()
    return tmp_path


@pytest.fixture()
def sample_yaml_file(tmp_path: Path) -> Path:
    """Create a sample YAML config file."""
    yaml_file = tmp_path / "conf" / "test.yml"
    yaml_file.parent.mkdir(parents=True, exist_ok=True)
    yaml_file.write_text("key: value\nnested:\n  a: 1\n  b: 2\n")
    return yaml_file


@pytest.fixture()
def sample_role_file(tmp_path: Path) -> Path:
    """Create a sample role text file."""
    role_file = tmp_path / "roles" / "test_role.txt"
    role_file.parent.mkdir(parents=True, exist_ok=True)
    role_file.write_text("You are a helpful test assistant.")
    return role_file


@pytest.fixture()
def sample_txt_file(tmp_path: Path) -> Path:
    """Create a sample text file for read_txt_file tests."""
    txt_file = tmp_path / "sample.txt"
    txt_file.write_text("line one\nline two\nline three\n")
    return txt_file
