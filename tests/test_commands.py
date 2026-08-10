# tests/test_commands.py

import subprocess
from unittest.mock import patch, MagicMock
import pytest

from dev_tools.commands.commit import run_commit
from dev_tools.commands.create_branch import run_create_branch
from dev_tools.commands.switch import run_switch
from dev_tools.commands.test_push import (
    auto_detect_test_command,
    parse_test_failure_output,
    check_ci_presence,
    get_primary_branch,
    run_test_push
)


# ==============================================================================
# TESTS FOR commit.py
# ==============================================================================

def test_commit_no_changes(capsys):
    with patch("subprocess.check_output") as mock_chk:
        # 1: repo top level, 2: current branch, 3: git status
        mock_chk.side_effect = ["/mock/repo", "main", ""]
        run_commit()
        captured = capsys.readouterr()
        assert "No changes detected." in captured.out


def test_commit_cancelled(capsys):
    with patch("subprocess.check_output") as mock_chk, \
         patch("builtins.input", return_value="n"):
        mock_chk.side_effect = ["/mock/repo", "main", " M file.py"]
        run_commit()
        captured = capsys.readouterr()
        assert "Commit cancelled." in captured.out


def test_commit_empty_message(capsys):
    with patch("subprocess.check_output") as mock_chk, \
         patch("builtins.input", side_effect=["y", ""]):
        mock_chk.side_effect = ["/mock/repo", "main", " M file.py"]
        run_commit()
        captured = capsys.readouterr()
        assert "Commit message cannot be empty." in captured.out


def test_commit_happy_path_with_upstream(capsys):
    with patch("subprocess.check_output") as mock_chk, \
         patch("subprocess.run") as mock_run, \
         patch("builtins.input", side_effect=["y", "feat: initial commit"]):
        # mock check_output: repo, branch, status, rev-parse @{u}
        mock_chk.side_effect = ["/mock/repo", "feature/test", " M file.py", "origin/feature/test"]
        # mock remote output
        mock_remote = MagicMock()
        mock_remote.stdout = "origin"
        mock_run.side_effect = [MagicMock(), MagicMock(), mock_remote, MagicMock()]
        
        run_commit()
        captured = capsys.readouterr()
        assert "Commit and push successful." in captured.out


def test_commit_happy_path_first_push(capsys):
    with patch("subprocess.check_output") as mock_chk, \
         patch("subprocess.run") as mock_run, \
         patch("builtins.input", side_effect=["y", "feat: first push"]):
        # mock check_output: repo, branch, status, rev-parse fails (no upstream)
        mock_chk.side_effect = [
            "/mock/repo",
            "feature/new",
            " M file.py",
            subprocess.CalledProcessError(128, "git")
        ]
        mock_remote = MagicMock()
        mock_remote.stdout = "origin"
        mock_run.side_effect = [MagicMock(), MagicMock(), mock_remote, MagicMock()]

        run_commit()
        captured = capsys.readouterr()
        assert "First push detected for branch 'feature/new'." in captured.out


def test_commit_no_remote(capsys):
    with patch("subprocess.check_output") as mock_chk, \
         patch("subprocess.run") as mock_run, \
         patch("builtins.input", side_effect=["y", "feat: local commit"]):
        mock_chk.side_effect = ["/mock/repo", "main", " M file.py"]
        mock_remote = MagicMock()
        mock_remote.stdout = ""
        mock_run.side_effect = [MagicMock(), MagicMock(), mock_remote]

        run_commit()
        captured = capsys.readouterr()
        assert "No remote configured, skipping push." in captured.out


def test_commit_file_not_found(capsys):
    with patch("subprocess.check_output", side_effect=FileNotFoundError):
        run_commit()
        captured = capsys.readouterr()
        assert "Git is not installed or not in PATH." in captured.out


# ==============================================================================
# TESTS FOR create_branch.py
# ==============================================================================

def test_create_branch_exit():
    with patch("subprocess.check_output", return_value="* main\n  dev"), \
         patch("builtins.input", return_value="exit"):
        run_create_branch()


def test_create_branch_validation_and_success(capsys):
    with patch("subprocess.check_output", return_value="* main\n  dev"), \
         patch("builtins.input", side_effect=["", "invalid branch", "main", "feature-cool"]), \
         patch("subprocess.run") as mock_run:
        run_create_branch()
        captured = capsys.readouterr()
        assert "Branch name cannot be empty." in captured.out
        assert "Branch names cannot contain spaces." in captured.out
        assert "Branch 'main' already exists." in captured.out
        assert "Created and switched to 'feature-cool'." in captured.out
        mock_run.assert_called_once_with(["git", "switch", "-c", "feature-cool"], check=True)


def test_create_branch_not_found(capsys):
    with patch("subprocess.check_output", side_effect=FileNotFoundError):
        run_create_branch()
        captured = capsys.readouterr()
        assert "Git is not installed or not in PATH." in captured.out


# ==============================================================================
# TESTS FOR switch.py
# ==============================================================================

def test_switch_no_branches(capsys):
    with patch("subprocess.check_output", return_value=""):
        run_switch()
        captured = capsys.readouterr()
        assert "No branches found." in captured.out


def test_switch_exit():
    with patch("subprocess.check_output", return_value="* main\n  dev"), \
         patch("builtins.input", return_value="exit"):
        run_switch()


def test_switch_validation_and_success(capsys):
    with patch("subprocess.check_output", return_value="* main\n  dev"), \
         patch("builtins.input", side_effect=["abc", "99", "1", "2"]), \
         patch("subprocess.run") as mock_run:
        run_switch()
        captured = capsys.readouterr()
        assert "Invalid selection." in captured.out
        assert "You are already on that branch." in captured.out
        assert "Now on branch 'dev'." in captured.out
        mock_run.assert_called_once_with(["git", "switch", "dev"], check=True)


def test_switch_git_not_found(capsys):
    with patch("subprocess.check_output", side_effect=FileNotFoundError):
        run_switch()
        captured = capsys.readouterr()
        assert "Git is not installed or not in PATH." in captured.out


# ==============================================================================
# TESTS FOR test_push.py
# ==============================================================================

def test_auto_detect_pytest(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pytest.ini").touch()
    assert auto_detect_test_command() == "pytest"


def test_auto_detect_npm(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "package.json").touch()
    assert auto_detect_test_command() == "npm test"


def test_auto_detect_cargo(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "Cargo.toml").touch()
    assert auto_detect_test_command() == "cargo test"


def test_auto_detect_go(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "go.mod").touch()
    assert auto_detect_test_command() == "go test ./..."


def test_auto_detect_fallback(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert auto_detect_test_command() == "pytest"


def test_parse_test_failure_pytest():
    sample_output = """
    =========================== FAILURES ===========================
    ________________________ test_user_login _______________________
    FAILED tests/test_auth.py::test_user_login - AssertionError: expected True
    FAILED tests/test_api.py::test_fetch_user - KeyError: 'id'
    =================== 2 failed, 10 passed in 0.5s ================
    """
    res = parse_test_failure_output(sample_output)
    assert len(res["failures"]) == 2
    assert "FAILED tests/test_auth.py::test_user_login" in res["failures"][0]


def test_parse_test_failure_unittest():
    sample_output = """
    FAIL: test_calculate (test_math.TestMath)
    ----------------------------------------------------------------------
    AssertionError: 4 != 5
    """
    res = parse_test_failure_output(sample_output)
    assert len(res["failures"]) == 1
    assert "FAIL: test_calculate (test_math.TestMath)" in res["failures"][0]


def test_parse_test_failure_jest():
    sample_output = """
    FAIL src/components/Button.test.js
    ● Button component › renders correctly
    """
    res = parse_test_failure_output(sample_output)
    assert len(res["failures"]) == 1
    assert "FAIL src/components/Button.test.js" in res["failures"][0]


def test_check_ci_presence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert not check_ci_presence()
    
    workflows = tmp_path / ".github" / "workflows"
    workflows.mkdir(parents=True)
    (workflows / "ci.yml").touch()
    assert check_ci_presence()


def test_run_test_push_failure_aborts(capsys):
    with patch("dev_tools.commands.test_push.auto_detect_test_command", return_value="pytest"), \
         patch("builtins.input", return_value=""), \
         patch("subprocess.run") as mock_run:
        mock_proc = MagicMock()
        mock_proc.returncode = 1
        mock_proc.stdout = "FAILED tests/test_foo.py::test_bar - Error"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        run_test_push()
        captured = capsys.readouterr()
        assert "TEST SUITE FAILED - PUSH ABORTED" in captured.out
        assert "FAILED tests/test_foo.py::test_bar" in captured.out


def test_run_test_push_success_main_branch(capsys):
    with patch("dev_tools.commands.test_push.auto_detect_test_command", return_value="pytest"), \
         patch("builtins.input", side_effect=["", "feat/my-feature", "fix issue", "n", "n"]), \
         patch("subprocess.run") as mock_run, \
         patch("subprocess.check_output") as mock_chk, \
         patch("dev_tools.commands.test_push.check_ci_presence", return_value=True), \
         patch("shutil.which", return_value="/usr/bin/gh"):
        
        # Test command run succeeds
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_proc.stdout = "All tests passed"
        mock_proc.stderr = ""
        mock_run.return_value = mock_proc

        # mock git check_output: repo, branch, status, rev-parse @{u}
        mock_chk.side_effect = [
            "/mock/repo",
            "main",
            " M file.py",
            "origin/feat/my-feature"
        ]

        run_test_push()
        captured = capsys.readouterr()
        assert "ALL TESTS PASSED SUCCESSFULLY!" in captured.out
        assert "Push to 'feat/my-feature' completed successfully!" in captured.out


def test_run_test_push_with_merge_to_main(capsys):
    with patch("dev_tools.commands.test_push.auto_detect_test_command", return_value="pytest"), \
         patch("builtins.input", side_effect=["", "feat/auto-merge", "commit message", "y", "y"]), \
         patch("subprocess.run") as mock_run, \
         patch("subprocess.check_output") as mock_chk, \
         patch("dev_tools.commands.test_push.check_ci_presence", return_value=False):
        
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_run.return_value = mock_proc

        mock_chk.side_effect = [
            "/mock/repo",
            "main",
            " M file.py",
            "origin/feat/auto-merge"
        ]

        run_test_push()
        captured = capsys.readouterr()
        assert "Successfully merged 'feat/auto-merge' into 'main' and pushed!" in captured.out
        assert "Now on branch 'main' with latest remote changes." in captured.out


def test_get_primary_branch():
    assert get_primary_branch("main") == "main"
    assert get_primary_branch("master") == "master"
    
    with patch("subprocess.check_output", return_value="* feat/foo\n  main\n  dev"):
        assert get_primary_branch("feat/foo") == "main"

    with patch("subprocess.check_output", return_value="* feat/foo\n  master\n  dev"):
        assert get_primary_branch("feat/foo") == "master"


def test_run_test_push_feature_branch_merge_to_main(capsys):
    with patch("dev_tools.commands.test_push.auto_detect_test_command", return_value="pytest"), \
         patch("builtins.input", side_effect=["", "1", "commit message", "y", "n"]), \
         patch("subprocess.run") as mock_run, \
         patch("subprocess.check_output") as mock_chk, \
         patch("dev_tools.commands.test_push.check_ci_presence", return_value=False):
        
        mock_proc = MagicMock()
        mock_proc.returncode = 0
        mock_run.return_value = mock_proc

        # check_output sequence:
        # 1: repo top level
        # 2: current branch ("feat/my-feature")
        # 3: status short
        # 4: rev-parse @{u}
        # 5: git branch (inside get_primary_branch)
        mock_chk.side_effect = [
            "/mock/repo",
            "feat/my-feature",
            " M file.py",
            "origin/feat/my-feature",
            "* feat/my-feature\n  main\n"
        ]

        run_test_push()
        captured = capsys.readouterr()
        assert "Successfully merged 'feat/my-feature' into 'main' and pushed!" in captured.out
        assert "Branch 'feat/my-feature' is now up-to-date with 'main'!" in captured.out



