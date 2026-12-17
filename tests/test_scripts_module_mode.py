"""The doc scripts import the way `python -m scripts.<name>` runs them (item 177).

Each of these scripts imports its siblings bare (`from doc_registry import ...`), which resolves
only when `scripts/` is `sys.path[0]`, as it is for `python scripts/<name>.py`. Imported as
`scripts.<name>` (the `python -m` way), `sys.path[0]` is the repo root and the import failed with
`ModuleNotFoundError` before any code ran. The fix is the one `scripts/check_doc_links.py` carries
(`tests/test_doc_links.py::test_checker_runs_the_module_way`).

The test imports each module in a fresh interpreter rather than running it: several of them write
files or need a built docs site when their `main()` runs, and the defect is in the import.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent

MODULE_MODE_SCRIPTS = (
    "check_doc_frontmatter",
    "check_doc_single_home",
    "check_docs_site_mermaid",
    "doc_lints",
    "docs_move",
    "project_docs_to_mdx",
)


@pytest.mark.parametrize("name", MODULE_MODE_SCRIPTS)
def test_script_imports_as_a_package_module(name: str) -> None:
    result = subprocess.run(  # noqa: S603 - trusted argv (sys.executable + a name from the tuple above)
        [sys.executable, "-c", f"import importlib; importlib.import_module('scripts.{name}')"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"import scripts.{name} failed:\n{result.stdout}{result.stderr}"
