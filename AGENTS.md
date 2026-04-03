# AGENTS.md - Agentic Coding Guidelines

> Project: ansible-ssh - SSH wrapper for Ansible dynamic inventory (zero dependencies)

## Project Overview

- **Language**: Python 3.9+
- **Package Manager**: `uv` (see `uv.lock`)
- **Build Backend**: hatchling
- **Entry Point**: `ansible_ssh.cli:main` (console script: `ansible-ssh`)
- **Dependencies**: Zero runtime dependencies (stdlib only)

## Build / Lint / Test Commands

```bash
# Install dependencies (dev includes pytest and ruff)
uv pip install -e ".[dev]"

# Run all tests
uv run pytest

# Run a single test file
uv run pytest tests/test_file.py

# Run a single test function
uv run pytest tests/test_file.py::test_function_name

# Run tests matching a pattern
uv run pytest -k "test_pattern"

# Run linter (ruff check)
uv run ruff check src/

# Run linter with auto-fix
uv run ruff check --fix src/

# Run formatter (ruff format)
uv run ruff format src/

# Format check only (dry-run)
uv run ruff format --check src/

# Type check (if mypy is added)
# uv run mypy src/

# Install the package in editable mode
uv pip install -e .

# Build the package
uv build
```

## Code Style Guidelines

### Formatting

- **Line Length**: 100 characters (configured in `pyproject.toml`)
- **Target Python**: 3.9+ (use modern syntax like `dict` instead of `Dict`)
- **Formatter**: `ruff format` (replaces black)

### Imports

```python
# Standard library only (zero dependencies rule!)
import argparse
import json
import os
import subprocess
import sys

# No third-party imports allowed at runtime
```

- Group imports: stdlib only (no third-party packages)
- Use absolute imports within the package
- Import order: standard library alphabetical

### Type Hints

- Use type hints for all function signatures
- Use built-in generics (Python 3.9+): `dict`, `list` instead of `Dict`, `List`
- Example: `def get_host_vars(inventory: str, hostname: str) -> dict:`

### Naming Conventions

- **Functions/Variables**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE` (if any)
- **Classes**: `PascalCase` (if any)
- **Modules**: `snake_case.py`
- **Private functions**: `_leading_underscore`

### Docstrings

- Use Google-style one-line docstrings for simple functions
- Multi-line docstrings for complex functions with Args/Returns
- Keep docstrings concise and clear

```python
def func(arg: str) -> dict:
    """Short description in imperative mood."""
    pass

def complex_func(arg: str, opt: bool = False) -> dict:
    """Short description.
    
    Longer description if needed.
    
    Args:
        arg: Description of arg
        opt: Description of opt
        
    Returns:
        Description of return value
    """
    pass
```

### Error Handling

- **CLI errors**: Print to `sys.stderr` and exit with code 1: `sys.exit(1)`
- **Error format**: `Error: Human-readable message`
- **Details**: Print additional context on subsequent lines
- Catch specific exceptions (`subprocess.CalledProcessError`, `json.JSONDecodeError`)
- Never swallow exceptions silently

```python
try:
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
except subprocess.CalledProcessError as e:
    print(f"Error: Failed to get host variables from inventory", file=sys.stderr)
    print(f"stderr: {e.stderr}", file=sys.stderr)
    sys.exit(1)
```

### Code Patterns

- Use `subprocess.run()` for external commands with `check=True`
- Use `os.execvp()` for process replacement (SSH execution)
- Use `argparse` for CLI argument parsing
- Pass unknown arguments through to SSH (use `parse_known_args()`)

## Project Structure

```
ansible-ssh/
├── src/
│   └── ansible_ssh/
│       ├── __init__.py      # Version info
│       └── cli.py            # Main CLI implementation
├── pyproject.toml            # Project config (ruff, pytest, etc.)
├── uv.lock                   # Dependency lock file
└── README.md                 # User documentation
```

## Testing Guidelines

- Test files should be in a `tests/` directory at project root
- Test function names: `test_<function_name>_<scenario>`
- Use `pytest` fixtures for setup
- Mock `subprocess.run()` and `os.execvp()` in tests
- Cover both success and error paths

## CI/CD Considerations

- This project uses `uv` not `pip` for dependency management
- Check `uv.lock` is up-to-date before committing
- Run `ruff check` and `ruff format --check` in CI
- Run `pytest` with coverage in CI

## Release Checklist

- Update version in `src/ansible_ssh/__init__.py`
- Update version in `pyproject.toml`
- Update `README.md` if needed
- Run full test suite: `uv run pytest`
- Run linting: `uv run ruff check src/`
- Build: `uv build`
