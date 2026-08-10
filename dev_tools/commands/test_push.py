# dev_tools/commands/test_push.py

import os
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path


def auto_detect_test_command() -> str:
    """
    Scans the current working directory to auto-detect the project's test runner framework.
    Returns a recommended default command string.
    """
    cwd = Path.cwd()

    # Python / pytest
    if (cwd / "pytest.ini").exists() or (cwd / "conftest.py").exists() or (cwd / "tests").is_dir():
        return "pytest"
    
    if (cwd / "pyproject.toml").exists():
        pyproject_text = (cwd / "pyproject.toml").read_text(encoding="utf-8", errors="ignore")
        if "pytest" in pyproject_text:
            return "pytest"

    # Node.js / npm
    if (cwd / "package.json").exists():
        return "npm test"

    # Rust / Cargo
    if (cwd / "Cargo.toml").exists():
        return "cargo test"

    # Go
    if (cwd / "go.mod").exists():
        return "go test ./..."

    # Python fallback
    if (cwd / "manage.py").exists():
        return "python manage.py test"

    return "pytest"


def parse_test_failure_output(output: str) -> dict:
    """
    Parses output from common test runners (pytest, unittest, jest/npm, cargo, etc.)
    and returns a structured dictionary of failure summaries and highlights.
    """
    failures = []
    lines = output.splitlines()

    # 1. Pytest parsing (FAILED path/file.py::test_name - Reason)
    pytest_failures = re.findall(r"(FAILED\s+[\w\./\\]+::[\w_]+.*)", output)
    if pytest_failures:
        for f in pytest_failures:
            failures.append(f.strip())

    # 2. Unittest / Generic Python parsing (FAIL: test_name (module.Class))
    unittest_failures = re.findall(r"((?:FAIL|ERROR):\s+[\w_]+\s+\([\w\.]+\))", output)
    if unittest_failures:
        for f in unittest_failures:
            failures.append(f.strip())

    # 3. Jest / npm test parsing (FAIL path/to/file.test.js or ✕ test description)
    jest_failures = re.findall(r"(FAIL\s+[\w\./\\]+)", output)
    if jest_failures:
        for f in jest_failures:
            failures.append(f.strip())

    # If no specific patterns matched, capture lines with 'FAIL', 'ERROR', or 'FAILED'
    if not failures:
        for line in lines:
            if any(keyword in line for keyword in ["FAILED", "FAIL", "ERROR:"]) and len(line.strip()) < 120:
                failures.append(line.strip())

    # Fallback: if still no specific line found, grab the last 10 non-empty lines
    summary_lines = [l for l in lines if l.strip()]
    tail_snippet = "\n".join(summary_lines[-12:]) if summary_lines else "No output captured."

    return {
        "failures": failures[:10],  # Cap at top 10 failed tests
        "tail_snippet": tail_snippet
    }


def get_primary_branch(current_branch: str) -> str:
    """
    Determines the repository's primary branch ('main' or 'master').
    If current_branch is already main/master, returns it.
    Otherwise, checks local git branches for 'main' or 'master'.
    """
    if current_branch in ["main", "master"]:
        return current_branch

    try:
        branches_output = subprocess.check_output(
            ["git", "branch"],
            text=True
        ).strip()
        branches = [b.strip().lstrip("* ").strip() for b in branches_output.splitlines()]
        if "main" in branches:
            return "main"
        if "master" in branches:
            return "master"
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

    return "main"


def check_ci_presence() -> bool:
    """
    Checks if the project has CI configuration (e.g. GitHub Actions workflows).
    """
    cwd = Path.cwd()
    github_workflows = cwd / ".github" / "workflows"
    return github_workflows.is_dir() and any(github_workflows.iterdir())


def run_test_push():
    """
    Executes the automated test verification and push pipeline:
    1. Detects or prompts for test command.
    2. Runs test suite and captures output.
    3. If tests fail: parses and displays failure details, then aborts.
    4. If tests pass: manages branch switching, staging, committing, and pushing.
    5. Checks for CI workflows and prompts for PR/merge options.
    """
    print("\n" + "=" * 60)
    print(" 🧪 DEVTOOL VERIFIED TEST & PUSH AUTOMATION")
    print("=" * 60)

    # Step 1: Detect / Prompt for Test Command
    detected_cmd = auto_detect_test_command()
    user_cmd = input(f"\nEnter test command to run [default: {detected_cmd}]: ").strip()
    test_cmd = user_cmd if user_cmd else detected_cmd

    print(f"\nRunning test suite: `{test_cmd}` ...\n")
    print("-" * 60)

    # Step 2: Run Test Command Safely
    try:
        process = subprocess.run(
            test_cmd,
            shell=True,
            text=True,
            capture_output=True
        )
        combined_output = (process.stdout or "") + "\n" + (process.stderr or "")

    except Exception as e:
        print(f"\n❌ Error executing test command '{test_cmd}': {e}")
        return

    # Step 3: Handle Test Failure
    if process.returncode != 0:
        parsed = parse_test_failure_output(combined_output)
        
        print("\n" + "=" * 60)
        print(" ❌ TEST SUITE FAILED - PUSH ABORTED")
        print("=" * 60)

        if parsed["failures"]:
            print("\nParsed Broken Tests:")
            for fail in parsed["failures"]:
                print(f"  • {fail}")
        else:
            print("\nCould not parse specific test names. Failure Log Tail:")

        print("\n--- Failure Log Snippet ---")
        print(parsed["tail_snippet"])
        print("-" * 60)
        print("\n⚠️ Push cancelled. Please fix broken tests before pushing.")
        return

    # Step 4: Tests Passed Successfully
    print("\n" + "=" * 60)
    print(" ✅ ALL TESTS PASSED SUCCESSFULLY!")
    print("=" * 60)

    # Resolve Git repo top level & current branch
    try:
        repo_path = subprocess.check_output(
            ["git", "rev-parse", "--show-toplevel"],
            text=True
        ).strip()
        current_branch = subprocess.check_output(
            ["git", "branch", "--show-current"],
            text=True
        ).strip()
    except subprocess.CalledProcessError:
        print("\n❌ Current directory is not a Git repository.")
        return
    except FileNotFoundError:
        print("\n❌ Git executable not found in PATH.")
        return

    repo_name = Path(repo_path).name
    print(f"\nRepository: {repo_name}")
    print(f"Current Branch: {current_branch}")

    # Step 5: Branch Strategy & Switching
    target_branch = current_branch
    is_protected_branch = current_branch in ["main", "master"]

    if is_protected_branch:
        print(f"\n⚠️ You are currently on protected branch '{current_branch}'.")
        print("Code must be pushed from a feature branch.")

        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        default_new_branch = f"feat/verified-{timestamp}"

        new_branch_input = input(f"\nEnter new branch name [default: {default_new_branch}]: ").strip()
        target_branch = new_branch_input if new_branch_input else default_new_branch

        print(f"\nCreating and switching to new branch '{target_branch}'...")
        subprocess.run(["git", "switch", "-c", target_branch], check=True)

    else:
        print(f"\nBranch Mode Options for '{current_branch}':")
        print("1. Push directly to current branch")
        print("2. Create and switch to a new feature branch")
        
        choice = input("\nSelect option (1/2) [default: 1]: ").strip()
        if choice == "2":
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            default_new_branch = f"feat/{current_branch}-{timestamp}"

            new_branch_input = input(f"\nEnter new branch name [default: {default_new_branch}]: ").strip()
            target_branch = new_branch_input if new_branch_input else default_new_branch

            print(f"\nCreating and switching to new branch '{target_branch}'...")
            subprocess.run(["git", "switch", "-c", target_branch], check=True)

    # Step 6: Stage and Commit Changes
    status_output = subprocess.check_output(["git", "status", "--short"], text=True).strip()

    if status_output:
        print("\nChanged Files:\n")
        print(status_output)

        commit_msg = input("\nEnter commit message for changes: ").strip()
        if not commit_msg:
            print("\nCommit message cannot be empty. Staging aborted.")
            return

        print("\nStaging changes (git add .)...")
        subprocess.run(["git", "add", "."], check=True)

        print(f"Committing changes (-m '{commit_msg}')...")
        subprocess.run(["git", "commit", "-m", commit_msg], check=True)
    else:
        print("\nNo uncommitted changes detected. Proceeding to push existing commits.")

    # Step 7: Push to Remote
    remote_check = subprocess.run(["git", "remote"], capture_output=True, text=True)
    if not remote_check.stdout.strip():
        print("\nNo Git remote configured. Skipping push.")
        return

    # Check for upstream branch
    try:
        subprocess.check_output(
            ["git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"],
            stderr=subprocess.DEVNULL,
            text=True
        )
        has_upstream = True
    except subprocess.CalledProcessError:
        has_upstream = False

    print(f"\nPushing to remote branch '{target_branch}'...")
    if has_upstream and target_branch == current_branch:
        subprocess.run(["git", "push"], check=True)
    else:
        subprocess.run(["git", "push", "-u", "origin", target_branch], check=True)

    print(f"\n✅ Push to '{target_branch}' completed successfully!")

    # Step 8: CI & Pull Request Helper
    ci_detected = check_ci_presence()
    if ci_detected:
        print("\n" + "-" * 60)
        print("🤖 [CI Detected] GitHub Actions workflow found in `.github/workflows`.")
        print("-" * 60)

        # Check if gh CLI is available
        gh_path = shutil.which("gh")
        if gh_path:
            create_pr = input("\nWould you like to open a GitHub Pull Request now? (y/n): ").strip().lower()
            if create_pr == "y":
                print("\nOpening Pull Request via GitHub CLI (`gh pr create`)...")
                subprocess.run(["gh", "pr", "create", "--fill"])
        else:
            print("\nTip: Install GitHub CLI (`gh`) to automatically open Pull Requests from DevTool.")

    # Step 9: Optional Merge Back into Main / Master
    primary_branch = get_primary_branch(current_branch)
    if target_branch != primary_branch:
        print("\n" + "-" * 60)
        merge_choice = input(f"\nMerge '{target_branch}' back into '{primary_branch}' now? (y/n) [default: n]: ").strip().lower()
        if merge_choice == "y":
            try:
                print(f"\nSwitching to '{primary_branch}'...")
                subprocess.run(["git", "switch", primary_branch], check=True)

                print(f"Merging '{target_branch}' into '{primary_branch}'...")
                subprocess.run(["git", "merge", target_branch], check=True)

                print(f"Pushing updated '{primary_branch}' to remote...")
                subprocess.run(["git", "push"], check=True)
                print(f"\n✅ Successfully merged '{target_branch}' into '{primary_branch}' and pushed!")

                delete_choice = input(f"\nDelete local feature branch '{target_branch}'? (y/n) [default: y]: ").strip().lower()
                if delete_choice != "n":
                    subprocess.run(["git", "branch", "-d", target_branch], check=True)
                    print(f"Deleted local branch '{target_branch}'.")
                    print(f"Pulling latest '{primary_branch}' from origin...")
                    subprocess.run(["git", "pull", "origin", primary_branch], check=True)
                    print(f"Now on branch '{primary_branch}' with latest remote changes.")
                else:
                    print(f"\nSwitching back to feature branch '{target_branch}'...")
                    subprocess.run(["git", "switch", target_branch], check=True)
                    print(f"Pulling latest '{primary_branch}' from origin into '{target_branch}'...")
                    subprocess.run(["git", "pull", "origin", primary_branch], check=True)
                    print(f"✅ Branch '{target_branch}' is now up-to-date with '{primary_branch}'!")

            except subprocess.CalledProcessError as e:
                print(f"\n❌ Error during merge: {e}")
                print(f"Please resolve any conflicts or issues on branch '{primary_branch}'.")

    print("\n🎉 Verified test & push pipeline completed!")
