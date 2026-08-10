# tests/test_menus.py

from unittest.mock import patch, MagicMock
import pytest

from dev_tools.menus.main_menu import main_menu
from dev_tools.menus.git_menu import git_menu
from dev_tools.menus.structure_menu import structure_menu
from dev_tools.menus.template_menu import template_menu
from dev_tools.menus.utilities_menu import utilities_menu


def test_main_menu_exit(capsys):
    with patch("builtins.input", return_value="5"):
        main_menu()
        captured = capsys.readouterr()
        assert "Exiting DevTool." in captured.out


def test_main_menu_invalid_then_exit(capsys):
    with patch("builtins.input", side_effect=["invalid", "5"]):
        main_menu()
        captured = capsys.readouterr()
        assert "Invalid choice." in captured.out


def test_main_menu_option_routing():
    mock_git = MagicMock()
    with patch("builtins.input", side_effect=["1", "5"]), \
         patch("dev_tools.menus.main_menu.git_menu", mock_git):
        main_menu()
        mock_git.assert_called_once()


def test_git_menu_back():
    with patch("builtins.input", return_value="5"):
        git_menu()


def test_git_menu_option_routing():
    mock_commit = MagicMock()
    with patch("builtins.input", side_effect=["1", "5"]), \
         patch("dev_tools.menus.git_menu.run_commit", mock_commit):
        git_menu()
        mock_commit.assert_called_once()


def test_git_menu_invalid(capsys):
    with patch("builtins.input", side_effect=["99", "5"]):
        git_menu()
        captured = capsys.readouterr()
        assert "Invalid choice." in captured.out


def test_structure_menu_back():
    with patch("builtins.input", return_value="3"):
        structure_menu()


def test_structure_menu_routing():
    mock_folder = MagicMock()
    with patch("builtins.input", side_effect=["1", "3"]), \
         patch("dev_tools.menus.structure_menu.run_folder_mode", mock_folder):
        structure_menu()
        mock_folder.assert_called_once()


def test_template_menu_back():
    with patch("builtins.input", return_value="2"):
        template_menu()


def test_template_menu_routing():
    mock_template = MagicMock()
    with patch("builtins.input", side_effect=["1", "2"]), \
         patch("dev_tools.menus.template_menu.run_template_mode", mock_template):
        template_menu()
        mock_template.assert_called_once()


def test_utilities_menu_back():
    with patch("builtins.input", return_value="2"):
        utilities_menu()


def test_utilities_menu_routing():
    mock_bundle = MagicMock()
    with patch("builtins.input", side_effect=["1", "2"]), \
         patch("dev_tools.menus.utilities_menu.run_bundle", mock_bundle):
        utilities_menu()
        mock_bundle.assert_called_once()
