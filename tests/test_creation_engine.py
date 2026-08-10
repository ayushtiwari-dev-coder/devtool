# tests/test_creation_engine.py

from pathlib import Path
from unittest.mock import patch, MagicMock
import pytest

from dev_tools.creation_engine.creator_folder import create_folder
from dev_tools.creation_engine.creator_file import create_file
from dev_tools.creation_engine.creator_structure import build_structure
from dev_tools.creation_engine.creator_template import copy_template
from dev_tools.creation_engine.creator_controller import (
    get_folder_name,
    get_file_names,
    run_folder_mode,
    run_structure_mode,
    run_template_mode
)


# ==============================================================================
# LOW-LEVEL ENGINE TESTS
# ==============================================================================

def test_create_folder(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = create_folder("nested/dir/path")
    assert folder.is_dir()
    assert (tmp_path / "nested" / "dir" / "path").exists()


def test_create_file_empty(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "my_dir").mkdir()
    file_path = create_file("my_dir", "test.py")
    assert file_path.is_file()
    assert file_path.read_text(encoding="utf-8") == ""


def test_create_file_with_content(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "my_dir").mkdir()
    file_path = create_file("my_dir", "config.json", '{"key": "val"}')
    assert file_path.is_file()
    assert file_path.read_text(encoding="utf-8") == '{"key": "val"}'


def test_build_structure(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    structure = {
        "services": [
            {"name": "auth.py", "content": "def auth(): pass"},
            {"name": "db.py"}
        ],
        "models": []
    }
    build_structure(structure)

    assert (tmp_path / "services" / "auth.py").read_text() == "def auth(): pass"
    assert (tmp_path / "services" / "db.py").exists()
    assert (tmp_path / "models").is_dir()


def test_copy_template(tmp_path):
    src = tmp_path / "template_src"
    src.mkdir()
    (src / "index.html").write_text("<h1>Hello</h1>")
    (src / "assets").mkdir()
    (src / "assets" / "style.css").write_text("body { color: red; }")

    dest = tmp_path / "cloned_app"

    copy_template(src, dest)

    assert (dest / "index.html").read_text() == "<h1>Hello</h1>"
    assert (dest / "assets" / "style.css").read_text() == "body { color: red; }"


# ==============================================================================
# CONTROLLER INTERACTIVE TESTS
# ==============================================================================

def test_get_folder_name():
    with patch("builtins.input", return_value="  my_folder  "):
        assert get_folder_name() == "my_folder"


def test_get_file_names():
    with patch("builtins.input", side_effect=["", "app.py", "done"]):
        files = get_file_names()
        assert len(files) == 1
        assert files[0]["name"] == "app.py"


def test_run_folder_mode_empty(capsys):
    with patch("builtins.input", return_value="done"):
        run_folder_mode()
        captured = capsys.readouterr()
        assert "No folders provided." in captured.out


def test_run_folder_mode_happy_path(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with patch("builtins.input", side_effect=["", "folder_a", "done"]):
        run_folder_mode()
        captured = capsys.readouterr()
        assert "Folders created successfully." in captured.out
        assert (tmp_path / "folder_a").is_dir()


def test_run_structure_mode_empty(capsys):
    with patch("builtins.input", return_value="done"):
        run_structure_mode()
        captured = capsys.readouterr()
        assert "No structure provided." in captured.out


def test_run_structure_mode_happy_path(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    with patch("builtins.input", side_effect=["", "api", "index.py", "done", "done"]):
        run_structure_mode()
        captured = capsys.readouterr()
        assert "Structure created successfully." in captured.out
        assert (tmp_path / "api" / "index.py").exists()


def make_path_mock(templates_dir):
    def path_side_effect(arg=None, *args, **kwargs):
        if arg and str(arg).endswith("creator_controller.py"):
            mock_file = MagicMock()
            mock_file.resolve().parent.parent.__truediv__.return_value = templates_dir
            return mock_file
        return Path(arg) if arg else Path()
    return path_side_effect


def test_run_template_mode_no_templates_dir(tmp_path, capsys):
    fake_template_dir = tmp_path / "non_existent_templates"

    with patch("dev_tools.creation_engine.creator_controller.Path", side_effect=make_path_mock(fake_template_dir)):
        run_template_mode()
        captured = capsys.readouterr()
        assert "Created templates folder inside your DevTool at:" in captured.out


def test_run_template_mode_empty_templates(tmp_path, capsys):
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir()

    with patch("dev_tools.creation_engine.creator_controller.Path", side_effect=make_path_mock(templates_dir)):
        run_template_mode()
        captured = capsys.readouterr()
        assert "No templates found!" in captured.out


def test_run_template_mode_exit(tmp_path):
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir()
    (templates_dir / "starter_template").mkdir()

    with patch("dev_tools.creation_engine.creator_controller.Path", side_effect=make_path_mock(templates_dir)), \
         patch("builtins.input", return_value="exit"):
        run_template_mode()


def test_run_template_mode_invalid_choice(tmp_path, capsys):
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir()
    (templates_dir / "starter_template").mkdir()

    with patch("dev_tools.creation_engine.creator_controller.Path", side_effect=make_path_mock(templates_dir)), \
         patch("builtins.input", return_value="99"):
        run_template_mode()
        captured = capsys.readouterr()
        assert "Invalid selection." in captured.out


def test_run_template_mode_happy_path(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    templates_dir = tmp_path / "templates"
    templates_dir.mkdir()
    tmpl = templates_dir / "my_starter"
    tmpl.mkdir()
    (tmpl / "README.md").write_text("Hello")

    with patch("dev_tools.creation_engine.creator_controller.Path", side_effect=make_path_mock(templates_dir)), \
         patch("builtins.input", side_effect=["1", "my_new_app"]):
        run_template_mode()
        captured = capsys.readouterr()
        assert "Successfully generated 'my_starter' template inside 'my_new_app'!" in captured.out
        assert (tmp_path / "my_new_app" / "README.md").read_text() == "Hello"
