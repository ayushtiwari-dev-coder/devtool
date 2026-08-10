# AGENTS.md - DevTool Codebase Guide

This document provides a comprehensive technical overview of the `devtool` repository. It serves as an architectural cheat sheet and codebase reference for AI agents and developer tools so that full codebase scans can be avoided in future sessions.

---

## 1. Project Overview & Packaging

`devtool` (v0.1.0) is a Python-based CLI application that automates developer workflows including Git operations, directory/file structure generation, template cloning, and codebase context bundling.

- **Package Config (`pyproject.toml`)**:
  ```toml
  [project]
  name="devtool"
  version="0.1.0"

  [project.scripts]
  devtool="dev_tools.cli:main"
  ```
- **CLI Dual Mode**: Supports both direct sub-command execution (`devtool commit`, `devtool bundle`) and interactive menu navigation when executed without arguments (`devtool`).

---

## 2. File Structure & Directory Tree

```
dev_tools/
├── pyproject.toml                         # Packaging specification & entrypoint registration
├── test.py                                # Test script demonstrating build_structure API
├── AGENTS.md                              # AI agent reference document
├── tests/                                 # Unit & Integration Test Suite (63 tests)
│   ├── __init__.py
│   ├── test_cli.py                        # Tests for CLI entry point & command router
│   ├── test_commands.py                   # Tests for Git & test-push commands
│   ├── test_creation_engine.py            # Tests for folder/file/structure/template generation
│   ├── test_menus.py                      # Tests for terminal interactive menu loops
│   └── test_utilities.py                  # Tests for codebase context bundler
└── dev_tools/                             # Core Python package
    ├── __init__.py
    ├── cli.py                             # Main CLI entry point and command router
    ├── commands/                          # Git command automation module
    │   ├── commit.py                      # Smart git add, commit, and push flow
    │   ├── create_branch.py               # Interactive branch creator and validator
    │   └── switch.py                      # Interactive indexed branch switcher
    ├── creation_engine/                   # Directory, file, and template generation engine
    │   ├── creator_controller.py          # Interactive prompt handlers for scaffolding & templates
    │   ├── creator_file.py                # File creation and text writing utility
    │   ├── creator_folder.py              # Directory creation utility
    │   ├── creator_structure.py           # Dict-driven batch structure builder
    │   └── creator_template.py            # Recursive template directory copy engine
    ├── menus/                             # Terminal interactive menu system
    │   ├── main_menu.py                   # Root navigation menu loop
    │   ├── git_menu.py                    # Menu wrapper for Git commands
    │   ├── structure_menu.py              # Menu wrapper for structure creation
    │   ├── template_menu.py               # Menu wrapper for template generation
    │   └── utilities_menu.py              # Menu wrapper for utility actions
    ├── templates/                         # Local template repository
    │   └── multi_tenant_login_flow/       # Starter template directory
    └── utilities/                         # Helper utilities
        └── bundler.py                     # Project context aggregator for LLMs
```

---

## 3. Module Specifications & Component Details

### 3.1 Main Router: [`dev_tools/cli.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/cli.py)
- **Functions**:
  - `main()`: Entry point for `devtool`.
- **Logic**:
  - Checks `sys.argv`. If length `< 2`, launches [`main_menu()`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/menus/main_menu.py).
  - Otherwise, matches `sys.argv[1]` (case-insensitive) against `COMMANDS` dictionary:
    - `"commit"` $\rightarrow$ `run_commit`
    - `"switch"` $\rightarrow$ `run_switch`
    - `"new-branch"` $\rightarrow$ `run_create_branch`
    - `"test-push"` $\rightarrow$ `run_test_push`
    - `"folder"` $\rightarrow$ `run_folder_mode`
    - `"structure"` $\rightarrow$ `run_structure_mode`
    - `"template"` $\rightarrow$ `run_template_mode`
    - `"bundle"` $\rightarrow$ `run_bundle`
  - Traps `KeyboardInterrupt` gracefully and catches unhandled exceptions with exit code `1`.

---

### 3.2 Navigation Menus: [`dev_tools/menus/`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/menus/)
Terminal-based interactive loops using input selection:
- [`main_menu.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/menus/main_menu.py): Main menu offering 1. Git Commands, 2. Structure, 3. Templates, 4. Utilities, 5. Exit.
- [`git_menu.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/menus/git_menu.py): Menu wrapper for Git commands (`commit`, `switch`, `new-branch`).
- [`structure_menu.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/menus/structure_menu.py): Options for single folder or full structure creation.
- [`template_menu.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/menus/template_menu.py): Option to copy starter templates.
- [`utilities_menu.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/menus/utilities_menu.py): Option to trigger context bundler.

---

### 3.3 Git Automation Engine: [`dev_tools/commands/`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/commands/)

#### `commit.py` (`run_commit`)
1. Resolves repository top-level directory (`git rev-parse --show-toplevel`) and current branch name (`git branch --show-current`).
2. Checks git status (`git status --short`). Returns early if clean.
3. Displays changed files and prompts user confirmation (`y/n`).
4. Prompts for a commit message (validates non-empty).
5. Runs `git add .` and `git commit -m "<message>"`.
6. Checks remote configuration (`git remote`). If no remote exists, completes after commit.
7. Checks for upstream tracking (`git rev-parse --abbrev-ref --symbolic-full-name @{u}`).
   - If upstream exists: runs `git push`.
   - If no upstream (first push): runs `git push -u origin <branch>`.

#### `create_branch.py` (`run_create_branch`)
1. Reads existing local branches (`git branch`).
2. Runs interactive loop prompting for new branch name:
   - Validates non-empty name.
   - Disallows spaces.
   - Ensures name does not already exist.
3. Executes `git switch -c <branch_name>`.

#### `switch.py` (`run_switch`)
1. Lists existing local branches with 1-based indexing, highlighting the active branch (`(current)`).
2. Prompts user to select branch index or type `exit`.
3. Validates index choice and checks if already on selected branch.
4. Executes `git switch <selected_branch>`.

#### `test_push.py` (`run_test_push`)
1. Auto-detects test runner framework (`pytest`, `npm test`, `cargo test`, `go test`) or accepts custom command input.
2. Runs the test suite, capturing stdout and stderr.
3. On Test Failure:
   - Aborts staging and pushing immediately.
   - Parses output to extract failed test files, test names, and error tracebacks in a clean summary.
4. On Test Pass:
   - Checks active Git branch. If on `main`/`master`, mandates creating a new feature branch (`git switch -c <name>`).
   - Stages (`git add .`), prompts for commit message, commits (`git commit -m`), and pushes to remote (`git push -u origin <branch>`).
   - Detects GitHub Actions CI workflows (`.github/workflows`) and offers pull request creation via GitHub CLI (`gh pr create`).
   - Interactively prompts to merge feature branch back into primary branch (`main`/`master`), pushes updated main, and offers cleanup of local feature branch (`git branch -d`).

---

### 3.4 Creation Engine: [`dev_tools/creation_engine/`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/creation_engine/)

#### Low-Level File System Helpers
- [`creator_folder.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/creation_engine/creator_folder.py) (`create_folder`): Calls `Path(folder_name).mkdir(parents=True, exist_ok=True)`.
- [`creator_file.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/creation_engine/creator_file.py) (`create_file`): Calls `Path(file_path).touch()` and writes string `content` if provided using UTF-8 encoding.
- [`creator_structure.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/creation_engine/creator_structure.py) (`build_structure`): Receives structure dict formatted as `{ folder_name: [ {"name": "filename.py", "content": "..."}, ... ] }` and recursively instantiates directories and files.
- [`creator_template.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/creation_engine/creator_template.py) (`copy_template`): Wraps `shutil.copytree(template_path, dest_path, dirs_exist_ok=True)` for recursive directory cloning.

#### Interactive Controller ([`creator_controller.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/creation_engine/creator_controller.py))
- `run_folder_mode()`: Collects directory names interactively until `'done'` and calls `build_structure` with empty file lists.
- `run_structure_mode()`: Interactively collects folder names and file lists per folder, then invokes `build_structure`.
- `run_template_mode()`:
  - Resolves internal templates directory at `dev_tools/templates/` relative to controller location.
  - Auto-creates `templates/` folder if absent.
  - Lists template subdirectories, prompts index choice, resolves destination path, and calls `copy_template`.

---

### 3.5 Utilities Engine: [`dev_tools/utilities/bundler.py`](file:///C:/Users/Admin/Desktop/dev_tools/dev_tools/utilities/bundler.py)
- **Purpose**: Combines project source files into a single structured output text file for LLM prompts/documentation.
- **Workflow**:
  1. Prompts for target file extensions (comma-separated or `'all'`).
  2. Prompts for output file name (default: `project_context.txt`).
  3. Traverses current directory (`.`) using `os.walk`.
  4. Filters out:
     - `IGNORED_DIRS`: `node_modules`, `.next`, `dist`, `build`, `out`, `coverage`, `__pycache__`, `venv`, `env`, `.venv`, `.tox`, `.pytest_cache`, `.ruff_cache`, `target`, `bin`, `obj`, `.git`, `.vscode`, `.idea`, `.svn`, `.DS_Store`. Modifies `dirs` in-place during `os.walk`.
     - `IGNORED_EXTENSIONS`: Compiled binaries (`.pyc`, `.exe`, `.so`, `.dll`, `.class`), images (`.png`, `.jpg`, `.svg`), archives (`.zip`, `.tar`), etc.
     - `IGNORED_FILES`: Lockfiles (`package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `poetry.lock`).
     - Output file self-reference.
  5. Formats each file block with header:
     ```
     ============================================================
     FILE: relative/path/to/file.ext
     ============================================================

     <file content>
     ```
  6. Catches `UnicodeDecodeError` to ignore any unhandled binary files.

---

### 3.6 Test Script: [`test.py`](file:///C:/Users/Admin/Desktop/dev_tools/test.py)
A lightweight verification script showing programmatic usage of `build_structure`:
```python
from dev_tools.creation_engine.creator_structure import build_structure

structure = {
    "database": [
        {"name": "connection.py"},
        {"name": "sql_handler.py"}
    ],
    "routes": [
        {"name": "user_routes.py"}
    ]
}

build_structure(structure)
```

---

## 4. Key Design Principles & Conventions

1. **Path Handling**: Always uses `pathlib.Path` for cross-platform compatibility (Windows backslashes vs POSIX forward slashes).
2. **Subprocess Calls**: Uses `subprocess.check_output` and `subprocess.run` with `text=True` / `capture_output=True` and standard error trapping (`CalledProcessError`, `FileNotFoundError`).
3. **Loop Termination**: Interactive CLI commands use `'exit'` or `'done'` strings for breaking prompt loops cleanly.
4. **Template Storage**: Internal templates are anchored relative to `creator_controller.py` path (`Path(__file__).resolve().parent.parent / "templates"`).

---
*End of AGENTS.md guide.*
