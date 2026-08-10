# tests/test_utilities.py

from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest

from dev_tools.utilities.bundler import run_bundle


def test_bundler_empty_extensions_cancels(capsys):
    with patch("builtins.input", return_value=""):
        run_bundle()
        captured = capsys.readouterr()
        assert "Operation cancelled: No extensions provided." in captured.out


def test_bundler_extension_filter_and_ignored(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    # Create directory structure
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("print('hello')", encoding="utf-8")
    (tmp_path / "src" / "script.js").write_text("console.log('hi')", encoding="utf-8")

    # Create ignored folder & binary extension
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "mod.py").write_text("ignored", encoding="utf-8")

    (tmp_path / "src" / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (tmp_path / "package-lock.json").write_text("{}", encoding="utf-8")

    with patch("builtins.input", side_effect=["py", "out.txt"]):
        run_bundle()

    output_path = tmp_path / "out.txt"
    assert output_path.exists()
    content = output_path.read_text(encoding="utf-8")

    assert "FILE: src/main.py" in content or "FILE: src\\main.py" in content
    assert "print('hello')" in content
    assert "script.js" not in content
    assert "node_modules" not in content
    assert "package-lock.json" not in content


def test_bundler_all_extensions_and_self_exclusion(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    (tmp_path / "a.py").write_text("code_a", encoding="utf-8")
    (tmp_path / "b.txt").write_text("code_b", encoding="utf-8")

    # Pre-create output file to test self-exclusion
    (tmp_path / "project_context.txt").write_text("old content", encoding="utf-8")

    with patch("builtins.input", side_effect=["all", ""]):
        run_bundle()

    output_path = tmp_path / "project_context.txt"
    content = output_path.read_text(encoding="utf-8")

    assert "FILE: a.py" in content
    assert "FILE: b.txt" in content
    # Assert old content was overwritten and not recursively included
    assert content.count("FILE:") == 2


def test_bundler_unicode_decode_error_resilience(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    # Create file with extension .txt but non-utf8 binary data
    bin_file = tmp_path / "invalid.txt"
    bin_file.write_bytes(b"\x80\x81\xFF\xFE")

    (tmp_path / "valid.txt").write_text("valid content", encoding="utf-8")

    with patch("builtins.input", side_effect=["txt", "bundle.txt"]):
        run_bundle()

    content = (tmp_path / "bundle.txt").read_text(encoding="utf-8")
    assert "valid content" in content
    assert "invalid.txt" not in content
