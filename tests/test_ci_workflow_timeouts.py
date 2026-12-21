"""The browser-test job in `ci.yml` has a time limit (item 48, accepted as a limit with one).

Item 48 recorded one green run of `UX / a11y / PDF (Playwright, py3.12)` at 14m49s against a
baseline near 5 minutes, never explained. The owner accepted the unexplained outlier as a limit
"with a job time limit" (2026-12-18), so a hung run stops at the limit instead of at GitHub's
360-minute default.

The bounds come from the job's observed durations (`docs/dev/diagnosis/run-loop-2026-12-19/limits.md`:
30 green runs, 6.2 to 9.6 minutes, median 7.0). The floor keeps a run as slow as the item's own
outlier passing, with room; the ceiling keeps the limit meaningful. This pins the setting, not the
runner: a slower runner can still time the job out, and that is the point.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
CI = REPO_ROOT / ".github" / "workflows" / "ci.yml"

# Item 48's green outlier was 14m49s; the floor is twice that, rounded up.
_FLOOR_MINUTES = 30
# Well under GitHub's 360-minute default, and about eight times the observed median.
_CEILING_MINUTES = 60


def _ux_job() -> dict[str, Any]:
    data = yaml.safe_load(CI.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    job = data["jobs"]["ux"]
    assert job["name"] == "UX / a11y / PDF (Playwright, py3.12)", job["name"]
    return job


def test_browser_job_has_a_time_limit() -> None:
    assert "timeout-minutes" in _ux_job(), (
        "the ux job has no timeout-minutes; a hung run would hold the runner for GitHub's "
        "360-minute default (item 48)"
    )


def test_browser_job_time_limit_clears_the_slowest_green_run_on_record() -> None:
    limit = _ux_job().get("timeout-minutes")
    assert isinstance(limit, int), limit
    assert _FLOOR_MINUTES <= limit <= _CEILING_MINUTES, limit
