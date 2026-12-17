"""No scroll in `static/app.js` hard-codes `behavior: 'smooth'` (item 237).

Each of the app's smooth scrolls takes its behavior from one helper that
returns `'auto'` under `prefers-reduced-motion: reduce`. A literal
`behavior: 'smooth'` would bypass it. The wizard site is also exercised in a
browser by `tests/ux/regression/test_20261217_reduced_motion_scrolls.py`.

Limit: a source check. It reads the object-literal spelling only, so a
behavior built some other way (a variable holding `'smooth'`) is not caught.
"""

from __future__ import annotations

import re
from pathlib import Path

_APP_JS = Path(__file__).resolve().parent.parent / "static" / "app.js"
_LITERAL_SMOOTH = re.compile(r"""behavior\s*:\s*['"]smooth['"]""")


def test_no_scroll_hard_codes_smooth_behavior() -> None:
    lines = _APP_JS.read_text(encoding="utf-8").splitlines()
    hits = [
        f"static/app.js:{n}: {ln.strip()}"
        for n, ln in enumerate(lines, 1)
        if _LITERAL_SMOOTH.search(ln)
    ]
    assert not hits, "smooth scroll that ignores prefers-reduced-motion:\n" + "\n".join(hits)


def test_the_helper_is_used_where_the_scrolls_are() -> None:
    src = _APP_JS.read_text(encoding="utf-8")
    assert "function _scrollBehavior()" in src
    assert "prefers-reduced-motion: reduce" in src
    # goHome's window.scrollTo, the iteration interview, the two in
    # scrollToFirstPending, and _wizardRender.
    assert src.count("behavior: _scrollBehavior()") == 5
