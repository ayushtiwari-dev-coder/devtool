# tests/test_cli.py

import sys
from unittest.mock import patch, MagicMock
import pytest

from dev_tools.cli import main, COMMANDS


def test_cli_no_args_launches_main_menu():
    with patch.object(sys, "argv", ["devtool"]), \
         patch("dev_tools.cli.main_menu") as mock_menu:
        main()
        mock_menu.assert_called_once()


def test_cli_known_command_execution():
    mock_func = MagicMock()
    with patch.dict(COMMANDS, {"commit": mock_func}), \
         patch.object(sys, "argv", ["devtool", "commit"]):
        main()
        mock_func.assert_called_once()


def test_cli_case_insensitive_command():
    mock_func = MagicMock()
    with patch.dict(COMMANDS, {"commit": mock_func}), \
         patch.object(sys, "argv", ["devtool", "COMMIT"]):
        main()
        mock_func.assert_called_once()


def test_cli_unknown_command(capsys):
    with patch.object(sys, "argv", ["devtool", "unknown_cmd"]):
        main()
        captured = capsys.readouterr()
        assert "Unknown command: unknown_cmd" in captured.out
        assert "Available commands:" in captured.out


def test_cli_keyboard_interrupt(capsys):
    with patch.object(sys, "argv", ["devtool", "commit"]), \
         patch.dict(COMMANDS, {"commit": MagicMock(side_effect=KeyboardInterrupt)}):
        with pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Operation cancelled. Exiting DevTool..." in captured.out


def test_cli_generic_exception(capsys):
    with patch.object(sys, "argv", ["devtool", "commit"]), \
         patch.dict(COMMANDS, {"commit": MagicMock(side_effect=RuntimeError("Test error"))}):
        with pytest.raises(SystemExit) as exc_info:
            main()
        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "[DevTool Error] An unexpected error occurred: Test error" in captured.out
