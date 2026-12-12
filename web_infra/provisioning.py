"""Candidate provisioning helper shared by `app.py` and the blueprints.

`_get_or_provision_candidate` returns the candidate row for a user, creating it
from the user's config on first corpus write. It moved here (Sprint 8.3a) from
`app.py` and takes an explicit `configs_dir` (keyword-only) that it threads into
`onboarding.corpus_import.import_candidate_from_config` — so the onboarding layer
stops carrying its own path-constant front. Blueprints pass
`current_app.config["CONFIGS_DIR"]`.

`db.models` + `onboarding.corpus_import` are imported lazily inside the function
(as the original did) so `web_infra/` stays a light leaf that does not pull
SQLAlchemy / the importer at import time. `corpus_import` is LLM-free on this path.

P1 Hardening boundary: deterministic, no LLM calls (charter C-6).
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping

    from sqlalchemy.orm import Session

    from db.models import Candidate


# A profile is a config file plus a candidate row, and the two share no transaction. This
# lock is what joins them (item 133). Held by: creating a row from a config (below),
# creating a profile, saving a profile's config, uploading a résumé (which writes the
# config), and deleting a profile. So a row or a config can't be written for a profile that
# a delete is removing. Never taken on a plain row lookup.
# Users read it as `provisioning.PROFILE_LOCK` at the moment of use, not by importing the
# name, so a test can put a spy in its place and reach every one of them.
# One process only: a host that runs several worker processes is not covered.
PROFILE_LOCK = threading.Lock()


def _get_or_provision_candidate(
    session: Session, safe_user: str, *, configs_dir: Path
) -> Candidate | None:
    """Return the candidate row for safe_user, creating it from config if absent.

    Replaces the old "no candidate row yet -> needs_onboarding" gate. Every user
    starts config-only (create_user writes a config, not a DB row); the first
    corpus write provisions the row on demand. Reuses the idempotent,
    non-destructive import_candidate_from_config (identity + skills + certs +
    education from configs/{user}.config). The caller owns the commit.

    The row is created under `PROFILE_LOCK`, so a request that arrives while the profile is
    being deleted waits for the delete and then finds no config: the import raises
    `FileNotFoundError`, as it does for any profile whose config is gone, and no row is added.
    """
    from db.models import Candidate

    candidate = session.query(Candidate).filter_by(username=safe_user).first()
    if candidate is None:
        from onboarding.corpus_import import import_candidate_from_config

        with PROFILE_LOCK:
            # add + flush; the import looks the row up again itself before adding one.
            import_candidate_from_config(safe_user, session, configs_dir=configs_dir)
        candidate = session.query(Candidate).filter_by(username=safe_user).first()
    return candidate


# The profile fields Settings owns. Nothing else in the app writes them on the row
# (docs/dev/diagnosis/profile-edits-reach-ai.md), so the saved config is their source of truth.
SETTINGS_PROFILE_FIELDS: tuple[str, ...] = (
    "name",
    "email",
    "phone",
    "linkedin_url",
    "website_url",
    "notes",
)


def sync_candidate_profile(session: Session, safe_user: str, config: Mapping[str, Any]) -> bool:
    """Copy the Settings-owned profile fields from a saved config onto the candidate row.

    Item 130: the prompts and the document header read these fields from the row, but
    Settings only wrote the config file, and the one config-to-row copy fills empty fields
    only. So an onboarded user's edits, Notes above all, never reached the AI.

    One query. Overwrites, and clears a field the config leaves empty, because a cleared
    Notes box must stop steering the model. Returns False and writes nothing when the user
    has no row yet: provisioning will copy the config when the row is created, and a
    config-only user must stay config-only. The caller owns the commit.
    """
    from db.models import Candidate

    candidate = session.query(Candidate).filter_by(username=safe_user).first()
    if candidate is None:
        return False
    for field in SETTINGS_PROFILE_FIELDS:
        setattr(candidate, field, config.get(field) or None)
    return True
