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

import logging
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping

    from sqlalchemy.orm import Session

    from db.models import Candidate

logger = logging.getLogger(__name__)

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


#: Beside the database: present once `repair_stale_profile_rows` has finished for a data folder.
PROFILE_REPAIR_MARKER = "resume.sqlite-profile-repair"


def repair_stale_profile_rows(base_dir: Path, configs_dir: Path) -> None:
    """Copy every saved config onto its candidate row, once per data folder (item 201).

    Rows that went stale before item 130's fix are otherwise repaired only by the next
    Settings save. The copy is `sync_candidate_profile`. The config is never the older side:
    the app only ever fills these fields on a row from a config, and since item 130 a save
    writes both. A row whose config is missing or empty is left alone, and no row is created.

    "Once" is the marker file, not a schema change. It sits in the database's folder, so a
    backup carries it with the rows and a new data folder starts without it. It is written
    only when every profile was copied; after a failure the next start tries them all again,
    which is safe because the copy is idempotent.

    Never raises: a failure is logged and the app starts. It does not call `init_db`, because
    a migration run in a checkout disables every existing logger (alembic's `fileConfig`),
    which would swallow that log line and the server's own.
    """
    marker = base_dir / "db" / PROFILE_REPAIR_MARKER
    try:
        if marker.exists():
            return  # before the import below: `import app` does not load SQLAlchemy
        from db import session as db_session

        if not db_session.DEFAULT_DB_PATH.exists():
            return  # a first run: no rows yet, and nothing here should create the database
        try:
            if _copy_every_config(db_session.get_session(), configs_dir):
                marker.parent.mkdir(parents=True, exist_ok=True)
                marker.write_text("Item 201: profile rows repaired from configs.\n", "utf-8")
        finally:
            # The reloader's supervisor never serves, so it must not keep the file open.
            db_session.get_engine().dispose()
    except Exception:
        logger.exception("Could not repair the saved profiles; the next start tries again")


def _copy_every_config(session: Session, configs_dir: Path) -> bool:
    """Sync each profile in its own transaction; True when none failed. Closes `session`.

    One indexed lookup per config file, and an UPDATE only for a row that differs.
    """
    from web_infra.config_io import _load_config

    failed = repaired = 0
    try:
        for path in sorted(configs_dir.glob("*.config")):
            user = path.stem
            try:
                config = _load_config(user, configs_dir=configs_dir)
                if config and sync_candidate_profile(session, user, config):
                    changed = any(session.is_modified(row) for row in session.dirty)
                    session.commit()
                    repaired += changed
            except Exception as exc:
                session.rollback()
                failed += 1
                # The type only: SQLAlchemy's message quotes the values it was writing.
                logger.error("Could not repair the profile row of %s: %s", user, type(exc).__name__)
    finally:
        session.close()
    logger.info("Profile rows repaired from Settings: %d (failed: %d)", repaired, failed)
    return failed == 0
