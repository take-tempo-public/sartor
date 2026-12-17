"""Regression: the app's own scrolls are instant under reduced motion (item 237).

Five scrolls in `static/app.js` passed `behavior: 'smooth'` whatever the
person's `prefers-reduced-motion` setting: the wizard's scroll to the active
step's panel (`_wizardRender`), the iteration interview's scroll to its
questions, the two in `scrollToFirstPending`, and `goHome`'s
`window.scrollTo`.
The CSS already honours the setting (`static/style.css`'s
`prefers-reduced-motion` blocks); these calls did not.

The browser test reaches the wizard site, the one a test can reach without a
paid call or a seeded review queue. It observes two things under
`reduced_motion="reduce"`: the `behavior` the call passed (a spy installed
before `app.js` loads, so the product's own wrapper calls through it), and
that the page is at the panel's top straight after the call, in the same
task, where a smooth scroll has not moved yet. A control arm with
`reduced_motion="no-preference"` on the same page must still pass
`'smooth'` and must NOT be at the panel's top in the same task; without it,
an instant result could come from a browser that does not animate at all.

The other four sites are covered without a browser by
`tests/test_reduced_motion_scroll_sites.py`, which refuses a literal
`behavior: 'smooth'` anywhere in `static/app.js`.

Limits: one site is driven in a browser; the person changing the setting
while a smooth scroll is moving is not exercised.
"""

from __future__ import annotations

from types import ModuleType

import pytest
from playwright.sync_api import Page

from tests.ux.seeding import seed_exp_with_bullets, seed_user
from tests.ux.stubs import install_llm_stubs
from ui_pages import BasePage, UserPickerPage

# Installed before app.js runs, so app.js's `_scrollRestoreNative` captures
# this wrapper and every product call goes through it.
_SIV_SPY_JS = r"""
(() => {
  window.__sivCalls = [];
  const siv = Element.prototype.scrollIntoView;
  Element.prototype.scrollIntoView = function (...a) {
    window.__sivCalls.push({el: this.id || this.tagName, arg: a[0] === undefined ? null : a[0]});
    return siv.apply(this, a);
  };
})();
"""

# Counts animation frames until scrollY has held still for 10 frames.
_SETTLE_JS = r"""
() => new Promise((resolve) => {
  let last = -1, still = 0, frames = 0;
  const tick = () => {
    frames++;
    const y = window.scrollY;
    still = (y === last) ? still + 1 : 0;
    last = y;
    if (still >= 10 || frames > 600) resolve({y: y, stable: still >= 10});
    else requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
})
"""

# Renders the wizard from the top of the page and reads the position in the
# same task, before any animation frame can run.
_RENDER_AND_READ_JS = r"""
() => {
  window.__sivCalls = [];
  const panel = document.getElementById('panelJD');
  const panelTop = Math.round(panel.getBoundingClientRect().top + window.scrollY);
  _wizardRender();
  const calls = window.__sivCalls.filter(c => c.el === 'panelJD');
  return {
    panel_top: panelTop,
    y_same_task: Math.round(window.scrollY),
    behavior: calls.length ? (calls[calls.length - 1].arg || {}).behavior : 'NO CALL',
  };
}
"""


def _to_top(page: Page) -> None:
    page.evaluate("() => window.scrollTo(0, 0)")
    settled = page.evaluate(_SETTLE_JS)
    assert settled["stable"] and settled["y"] == 0, f"could not return to the top: {settled}"


@pytest.mark.ux
@pytest.mark.slow
def test_wizard_scroll_is_instant_under_reduced_motion(
    page: Page,
    live_server: str,
    ux_app: ModuleType,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cid = seed_user(ux_app, "alice")
    seed_exp_with_bullets(cid, company="Company 0")
    install_llm_stubs(ux_app, monkeypatch)

    page.add_init_script(_SIV_SPY_JS)
    page.emulate_media(reduced_motion="no-preference")
    BasePage(page, live_server).load()
    UserPickerPage(page, live_server).select("alice")
    page.wait_for_function(
        "() => (window.__sivCalls || []).some(c => c.el === 'panelJD')", timeout=15_000
    )
    page.evaluate(_SETTLE_JS)
    # Tall enough that the panel's top is reachable and nothing is clamped.
    page.evaluate(
        "() => { const s = document.createElement('div'); s.style.height = '3000px';"
        " document.body.appendChild(s); }"
    )

    # Control arm: no preference, so the scroll is smooth and has not moved
    # by the end of the task that started it.
    _to_top(page)
    control = page.evaluate(_RENDER_AND_READ_JS)
    assert control["panel_top"] > 50, f"setup: panel already at the top: {control}"
    assert control["behavior"] == "smooth", f"control arm: {control}"
    assert control["y_same_task"] < control["panel_top"] - 1, (
        f"control arm: the smooth scroll reached the panel in the same task ({control}); "
        f"this browser does not animate, so the reduced arm would prove nothing"
    )
    page.evaluate(_SETTLE_JS)

    # Reduced motion: the same render passes 'auto' and the page is already
    # at the panel's top.
    page.emulate_media(reduced_motion="reduce")
    _to_top(page)
    reduced = page.evaluate(_RENDER_AND_READ_JS)
    assert reduced["behavior"] == "auto", (
        f"under prefers-reduced-motion: reduce the wizard's scrollIntoView passed "
        f"behavior={reduced['behavior']!r}: {reduced}"
    )
    assert abs(reduced["y_same_task"] - reduced["panel_top"]) <= 1, (
        f"under prefers-reduced-motion: reduce the page was not at the panel's top "
        f"straight after the call: {reduced}"
    )
