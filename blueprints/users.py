"""Users / config seam — the SPA shell + per-user config CRUD + profile fetch.

The sixth domain blueprint extracted from `app.py` (Sprint 8.3g, the app.py ->
blueprints decomposition). Owns the six routes that serve the single-page-app
shell, list/create users, read/write a user's `configs/<user>.config`, and run the
opt-in profile scrape:

    GET    /                                       index
    GET    /api/users                              list_users
    POST   /api/users                              create_user
    DELETE /api/users/<u>                          delete_user
    GET    /api/users/<u>/config                   get_config
    PUT    /api/users/<u>/config                   update_config
    POST   /api/users/<u>/profile/fetch            fetch_profile

Also owns the aggregate roster read (Wave 2 recruiter tier — UX review F-08/F-17,
2026-07-07):

    GET    /api/candidates/roster                  candidate_roster

`candidate_roster` is ONE query-bounded response (candidates + their active
applications) that the frontend uses BOTH for the searchable candidate-roster
picker (F-08 — replaces the flat username `<select>` as the discoverable front
door, which still exists underneath and still drives `currentUser`) and the
cross-candidate pipeline board (F-17 — every candidate's applications grouped
by status). See its docstring for the three-query design that keeps it constant
regardless of candidate/application count (mirrors
`applications.list_applications`'s selectinload + grouped-count discipline).

Reads paths from `current_app.config[...]` at request time (never a module-global
import) and shares the security / config-io / provisioning helpers from
`web_infra` — so a test isolates the routes with
`create_app(Config(base_dir=tmp_path))`, no monkeypatching of module globals. The
blueprint never imports `app.py` (leaf-ward direction only); the DB-layer and
`scraper` imports stay lazy inside `fetch_profile`, as in the monolith.

None of these routes call an LLM. `fetch_profile`'s only network egress happens
inside `scraper.py` (already on the PX-08 egress allowlist) — this module imports
no network library, so it is NOT on the egress allowlist.
"""

from __future__ import annotations

import logging
import os
import shutil
from typing import TYPE_CHECKING, cast

from flask import (
    Blueprint,
    current_app,
    jsonify,
    make_response,
    render_template,
    request,
)
from flask.typing import ResponseReturnValue
from spectree import Response as OpenApiResponse
from werkzeug.utils import secure_filename

from hardening import validate_config
from instance import HEARTBEAT_S
from preflight import pdf_available
from web_infra import (
    _get_or_provision_candidate,
    _load_config,
    _safe_username,
    _save_config,
    _within,
    provisioning,
    spec,
)
from web_infra.openapi import UserConfigResponse, UsersListResponse

if TYPE_CHECKING:
    from pathlib import Path

    from db.models import Candidate

logger = logging.getLogger(__name__)

users_bp = Blueprint("users", __name__)

# The sample profiles whose files the repository tracks (`configs/example.config`,
# `configs/testuser.config`, `resumes/testuser/`). A source checkout lists them as profiles,
# and deleting one there removes tracked files, so `delete_user` refuses them by name.
_SAMPLE_PROFILES = frozenset({"example", "testuser"})

# Names `create_user` refuses, compared without regard to letter case: the sample profiles
# above, and `bundled`, which is the shipped templates' folder under the personas directory.
# A profile made before they were refused keeps its name; the page marks it in the picker
# (`_hasReservedName` in static/app.js). Nothing renames or moves it.
_RESERVED_PROFILE_NAMES = _SAMPLE_PROFILES | {"bundled"}


@users_bp.route("/")
def index() -> ResponseReturnValue:
    """Serve the single-page app shell.

    Cache headers are set to `no-cache` so a freshly-deployed
    `templates/index.html` is always picked up on the next request —
    avoids the "I shipped a UI change but the user still sees the old
    button set" footgun. Static CSS/JS continue to use Flask's
    default caching; we cache-bust those by file path when needed.

    `pdf_available` (item 103) tells the shell whether to offer PDF at all.
    Chromium's absence used to be a *warning* at setup time and an *exception*
    at use time, with nothing in between: the PDF option stayed selectable on a
    machine that could not render one. The probe is `lru_cache`d in `preflight`,
    so this costs one dictionary lookup per page load, not a filesystem walk —
    and it is read here, in the shell route, rather than per download request.

    Items 146/147: `quit_available` shows the Settings "Quit" control only when this
    process can stop itself (started by `sartor`, not a WSGI host); `idle_heartbeat_s`
    is the page's keep-alive period, set only when `--idle-timeout` is on, so a default
    run makes no extra request.
    """
    idle_on = current_app.config.get("IDLE_TRACKER") is not None
    resp = make_response(
        render_template(
            "index.html",
            pdf_available=pdf_available(),
            quit_available=current_app.config.get("SHUTDOWN_FN") is not None,
            idle_heartbeat_s=HEARTBEAT_S if idle_on else None,
            sample_profiles=sorted(_SAMPLE_PROFILES),
            reserved_profiles=sorted(_RESERVED_PROFILE_NAMES),
        )
    )
    resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp


@users_bp.route("/api/users", methods=["GET"])
@spec.validate(
    resp=OpenApiResponse(HTTP_200=UsersListResponse),
    skip_validation=True,
    tags=["users"],
)
def list_users() -> ResponseReturnValue:
    """List the usernames of all saved candidate configs."""
    configs_dir = current_app.config["CONFIGS_DIR"]
    users = [p.stem for p in configs_dir.glob("*.config")]
    return jsonify(users)


@users_bp.route("/api/users", methods=["POST"])
def create_user() -> ResponseReturnValue:
    """Create a user: write a default profile config and seed their resumes directory.

    Refused: a reserved name (400, `_RESERVED_PROFILE_NAMES`) and a name that is already
    taken (409). Both are compared without regard to letter case, because `Alice.config` and
    `alice.config` are one file on a case-insensitive filesystem. Before item 133 a taken
    name was accepted and that profile's config was rewritten with blanks.

    Also refused (409, with `leftovers`): a name with no config that still has a row, a
    folder or a same-named file under it (`_profile_leftovers`). The new profile would
    otherwise take those over as its own, or fail on the file. If that check itself fails,
    nothing is created and the answer is 500.
    """
    data = request.json
    username = data.get("username", "").strip()
    if not username:
        return jsonify({"error": "Username required"}), 400
    safe = secure_filename(username)
    if not safe:
        return jsonify({"error": "Invalid username"}), 400
    if safe.casefold() in _RESERVED_PROFILE_NAMES:
        return (
            jsonify(
                {"error": f"{safe} is a reserved name that Sartor uses itself. Choose another."}
            ),
            400,
        )

    config = {
        "name": data.get("name", username),
        "email": data.get("email", ""),
        "phone": data.get("phone", ""),
        "linkedin_url": data.get("linkedin_url", ""),
        "website_url": data.get("website_url", ""),
        "portfolio_urls": [],
        "skills": [],
        "certifications": [],
        "education_summary": "",
        "notes": "",
    }
    configs_dir = current_app.config["CONFIGS_DIR"]
    wanted = f"{safe}.config".casefold()
    leftovers: dict[str, str] = {}
    unchecked = False
    # The checks and the write go together under the lock, so two requests for one name
    # can't both pass them. One directory listing, the one `list_users` reads; then, for a
    # free name only, one listing per profile folder and one indexed lookup.
    with provisioning.PROFILE_LOCK:
        with os.scandir(configs_dir) as entries:
            taken = any(entry.name.casefold() == wanted for entry in entries)
        if not taken:
            try:
                leftovers = _profile_leftovers(safe)
            except Exception:
                logger.exception("Creating profile %s: could not check for leftovers", safe)
                unchecked = True
            if not leftovers and not unchecked:
                _save_config(safe, config, configs_dir=configs_dir)
    if taken:
        return (
            jsonify({"error": f"A profile named {safe} already exists. Choose another name."}),
            409,
        )
    if unchecked:
        return (
            jsonify(
                {
                    "error": "Sartor could not check whether that name is free, so no "
                    "profile was created. Try again."
                }
            ),
            500,
        )
    if leftovers:
        # A folder is the only leftover a person can clear by hand: records have no control
        # for it, and a same-named file can be one Sartor ships (`cover_letter.html`).
        only_folders = "database" not in leftovers and not any(
            words.startswith("the file ") for words in leftovers.values()
        )
        way_out = (
            "Choose another name, or remove what is there from Sartor's data folder first."
            if only_folders
            else "Choose another name."
        )
        return (
            jsonify(
                {
                    "error": f"The name {safe} can't be used, because Sartor already has "
                    f"something under it: {', '.join(leftovers.values())}. {way_out}",
                    "leftovers": list(leftovers),
                }
            ),
            409,
        )
    (current_app.config["RESUMES_DIR"] / safe).mkdir(exist_ok=True)
    logger.info("Created user: %s", safe)
    return jsonify({"username": safe, "config": config})


# A profile's three folders: the label the routes answer with, and the config key of the
# root each lives under. `delete_user` removes them; `_profile_leftovers` looks in them.
_PROFILE_FOLDERS = (
    ("resumes", "RESUMES_DIR"),
    ("output", "OUTPUT_DIR"),
    ("personas", "PERSONAS_DIR"),
)

# How `delete_user` names each folder to the person.
_FOLDER_WORDS = {"resumes": "résumés", "output": "output", "personas": "templates"}


def _what_is_at(path: Path) -> str:
    """`"folder"`, `"empty folder"` or `"file"` for what is at `path`, `""` for nothing.

    Reads one directory entry at most. A folder that can't be listed is a `"folder"`, and
    anything else that is there (a dangling link too) is a `"file"`, so the caller refuses.
    """
    try:
        with os.scandir(path) as entries:
            return "folder" if next(entries, None) is not None else "empty folder"
    except (FileNotFoundError, NotADirectoryError):
        return "file" if os.path.lexists(path) else ""
    except OSError:
        return "folder"


def _profile_leftovers(name: str) -> dict[str, str]:
    """What is stored under `name` when no config carries it (item 133).

    Returns `{label: words}`: each of the profile's three folder places that has anything at
    it, an empty folder and a same-named file included, in `_PROFILE_FOLDERS` order; then
    `"database"` if a `candidate` row has exactly that username. The words say what is there
    and where (`the empty folder resumes/ghost`). Cost: one directory read per folder and one
    lookup on the unique `candidate.username` index, whatever the database holds.

    Called by `create_user` under `PROFILE_LOCK`, for a name with no config. Raises what the
    database raises; the caller answers that as "could not check".
    """
    from db.models import Candidate
    from db.session import get_session, init_db

    left: dict[str, str] = {}
    for label, key in _PROFILE_FOLDERS:
        root = current_app.config[key]
        found = _what_is_at(root / name)
        if found:
            left[label] = f"the {found} {root.name}/{name}"
    init_db()
    session = get_session()
    try:
        if session.query(Candidate.id).filter_by(username=name).first() is not None:
            left["database"] = "records in the database"
    finally:
        session.close()
    return left


def _resolves_to(path: Path, expected: Path) -> bool:
    """Whether `path`, with every link followed, is exactly `expected` (which is NOT resolved).

    The asymmetry is the point: resolving both sides would follow the same link twice and
    call a link to somewhere else "the same place". Case-insensitive where the filesystem is.
    """
    return os.path.normcase(str(path.resolve())) == os.path.normcase(str(expected))


def _is_same_dir(a: Path, b: Path) -> bool:
    """Whether `a` and `b` are the same directory on disk, whatever their spelling.

    `os.path.samefile` compares what the filesystem says, so `Bundled` and `bundled` are one
    directory on a case-insensitive filesystem that does not report the stored case back.
    Falls back to the resolved-path comparison when either cannot be examined.
    """
    try:
        return os.path.samefile(a, b)
    except OSError:
        return _resolves_to(a, b.resolve())


def _config_stored_as(username: str, configs_dir: Path) -> bool:
    """Whether `<username>.config` is in `configs_dir` under exactly that name, case included.

    `Path.exists()` says yes to `alice.config` when only `Alice.config` is there on a
    case-insensitive filesystem. One directory listing, the same one `list_users` reads.
    """
    wanted = f"{username}.config"
    with os.scandir(configs_dir) as entries:
        return any(entry.name == wanted for entry in entries)


def _delete_candidate_row(username: str) -> int:
    """Delete the one `candidate` row keyed by exactly `username`; return how many rows went.

    One DELETE statement: every table that leads to `candidate` does so through a foreign key
    declared ON DELETE CASCADE (or SET NULL), and `db.session` turns enforcement on for every
    connection, so the database removes the corpus, applications, runs and memory itself and
    this function never walks child rows. It refuses to delete when enforcement is off,
    because the delete would then orphan those rows.
    """
    from sqlalchemy import delete, text

    from db.models import Candidate
    from db.session import get_session, init_db

    init_db()
    session = get_session()
    try:
        if session.execute(text("PRAGMA foreign_keys")).scalar() != 1:
            raise RuntimeError("foreign keys are not enforced; refusing to delete the profile")
        result = session.execute(delete(Candidate).where(Candidate.username == username))
        session.commit()
        return int(getattr(result, "rowcount", 0) or 0)
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _is_database_busy(exc: BaseException) -> bool:
    """Whether `exc` is SQLite saying that another connection holds the database.

    Read from SQLite's own result code (SQLITE_BUSY 5 or SQLITE_LOCKED 6 in the low byte), on
    the driver's exception that SQLAlchemy keeps as `orig`, not from the message's wording.
    """
    code = getattr(getattr(exc, "orig", exc), "sqlite_errorcode", None)
    return isinstance(code, int) and code & 0xFF in (5, 6)


def _delete_failure_message(remaining: list[str], *, busy: bool) -> str:
    """What `delete_user` tells the person when the profile is only partly deleted.

    `remaining` holds a folder label when a folder could not go (the records were then not
    touched), only `"database"` when the records could not go, and nothing when it was the
    config. Each case has its own cause and its own way out.
    """
    folders = [_FOLDER_WORDS[label] for label in remaining if label in _FOLDER_WORDS]
    if folders:
        which = " and ".join(folders) + (" folders" if len(folders) > 1 else " folder")
        return (
            f"This profile is only partly deleted. Sartor could not remove its {which}; a "
            "file there may be open in another program. Its career corpus and applications "
            "are still there. Close that program, then delete the profile again."
        )
    if "database" not in remaining:
        return (
            "This profile is only partly deleted. Sartor could not remove its settings file; "
            "it may be open in another program. Everything else is gone. Close that program, "
            "then delete the profile again."
        )
    if busy:
        return (
            "This profile is only partly deleted, because Sartor's database is busy with other "
            "work, such as an import that is still running. Its files are gone; its career "
            "corpus and applications are still there. Wait for that work to finish, then "
            "delete the profile again."
        )
    return (
        "This profile is only partly deleted, because of a database error. Its files are gone; "
        "its career corpus and applications are still there. Delete the profile again; if that "
        "fails too, restart Sartor and try once more."
    )


@users_bp.route("/api/users/<username>", methods=["DELETE"])
def delete_user(username: str) -> ResponseReturnValue:
    """Permanently delete one profile and everything stored for it (item 133).

    The body must carry `{"confirm": "<username>"}`, the profile name as the person typed
    it; anything else is refused here, not only in the dialog. The name must be the stored
    one exactly, letter case included (404 otherwise): the database compares names exactly
    and a case-insensitive filesystem does not.

    Removed, in this order: `RESUMES_DIR/<user>`, `OUTPUT_DIR/<user>` and
    `PERSONAS_DIR/<user>`; then the `candidate` row with all its dependent rows; then
    `CONFIGS_DIR/<user>.config`. If a directory cannot be removed (a file open in another
    program, say) the answer is 500 with what remains, and neither the rows nor the config
    are touched: the profile is still listed, still has its corpus, and deleting again
    finishes the job. A busy database gets the same answer with its own message: the folders
    are gone by then, the rows and the config are not. The config goes last because it is what makes a profile exist. Every
    step is safe to repeat.

    Every path is checked before anything is removed. A directory must resolve to exactly
    `<root>/<user>`, so a link that points anywhere else is refused (403). Reported under
    `kept` and never removed: a personas directory that is the shipped templates' directory
    (a profile named `bundled`, in a checkout), and a plain file that carries the profile's
    name (`personas/cover_letter.html`).

    Refused (403) before anything is removed: the sample profiles in `_SAMPLE_PROFILES`.

    Not removed: rows in `logs/llm_calls.jsonl` (owner decision, 2026-12-11) and annotation
    fixtures, which are keyed by fixture name. The row and the config are removed under
    `PROFILE_LOCK`, which row creation also takes, so a request for the same profile that
    lands in between waits and then adds no row. A request that was already past its user
    check when the config went gets an error from the import, not a row. The lock covers
    one server process.
    """
    if secure_filename(username) != username:
        return jsonify({"error": "Invalid username"}), 400
    configs_dir = current_app.config["CONFIGS_DIR"]
    safe_user = _safe_username(username, configs_dir=configs_dir)
    if not safe_user or not _config_stored_as(safe_user, configs_dir):
        return jsonify({"error": "User not found"}), 404
    if safe_user in _SAMPLE_PROFILES:
        return (
            jsonify(
                {
                    "error": f"{safe_user} is a sample profile that comes with Sartor, "
                    "so it can't be deleted here."
                }
            ),
            403,
        )
    data = request.get_json(silent=True)
    confirm = data.get("confirm") if isinstance(data, dict) else None
    if not isinstance(confirm, str) or confirm != safe_user:
        return jsonify({"error": "Type the profile name exactly to confirm deleting it"}), 400

    config_path = configs_dir / f"{safe_user}.config"
    if not _within(config_path, configs_dir):
        return jsonify({"error": "Invalid config path"}), 403
    bundled_dir = current_app.config["BUNDLED_PERSONAS_DIR"]
    to_remove: list[tuple[str, Path]] = []
    kept: list[str] = []
    for label, key in _PROFILE_FOLDERS:
        root = current_app.config[key]
        target = root / safe_user
        if not os.path.lexists(target):
            continue
        if not target.is_dir():
            # A file that happens to carry the profile's name (`personas/cover_letter.html`
            # is a shipped one) is not this profile's folder. Left alone.
            kept.append(label)
            continue
        # `_within` alone would accept a link to another profile's folder under the same
        # root, so the folder must also resolve to exactly itself.
        if not _within(target, root) or not _resolves_to(target, root.resolve() / safe_user):
            return (
                jsonify({"error": f"This profile's {label} folder is not where it should be"}),
                403,
            )
        if label == "personas" and _is_same_dir(target, bundled_dir):
            kept.append(label)
            continue
        to_remove.append((label, target))

    removed: list[str] = []
    remaining: list[str] = []
    busy = False
    for label, target in to_remove:
        try:
            shutil.rmtree(target)
        except OSError:
            logger.exception(
                "Deleting profile %s: could not remove its %s folder", safe_user, label
            )
            remaining.append(label)
        else:
            removed.append(label)
    if remaining:
        remaining.append("database")
    else:
        # The rows and the config go together, last, under the lock that row creation also
        # takes (`_get_or_provision_candidate`). A request for this profile that arrives in
        # between waits, then finds no config and adds no row, so the row is deleted once.
        # The row goes first: if that fails the config stays, the profile is still listed,
        # and the delete can be repeated.
        with provisioning.PROFILE_LOCK:
            try:
                if _delete_candidate_row(safe_user):
                    removed.append("database")
            except Exception as exc:
                logger.exception("Deleting profile %s: could not remove its rows", safe_user)
                busy = _is_database_busy(exc)
                remaining.append("database")
            else:
                try:
                    config_path.unlink(missing_ok=True)
                except OSError:
                    logger.exception("Deleting profile %s: could not remove its config", safe_user)
                else:
                    removed.append("config")
    if "config" not in removed:
        return (
            jsonify(
                {
                    "error": _delete_failure_message(remaining, busy=busy),
                    "removed": removed,
                    "remaining": [*remaining, "config"],
                }
            ),
            500,
        )
    logger.info("Deleted user: %s (%s)", safe_user, ", ".join(removed))
    return jsonify({"ok": True, "username": safe_user, "removed": removed, "kept": kept})


@users_bp.route("/api/users/<username>/config", methods=["GET"])
@spec.validate(
    resp=OpenApiResponse(HTTP_200=UserConfigResponse),
    skip_validation=True,
    tags=["users"],
)
def get_config(username: str) -> ResponseReturnValue:
    """Return one user's saved profile config (404 if the user is unknown).

    Includes `needs_onboarding` (F-03/F-04, UX-W1): whether a Candidate DB row
    exists yet for this user — the same flag `/api/users/<u>/experiences` etc.
    already return. Phase C.4 removed the file-based analyze/generate path
    entirely (every call reads the DB corpus), so this is not a permanent
    "legacy mode" — it is a one-time PER-CANDIDATE state: before the first
    corpus-touching action (first Analyze, or any Career-corpus write),
    `_get_or_provision_candidate` has not yet run, so the flat config
    Skills/Certifications/Education fields are still the only source of truth.
    The instant it runs, it seeds Skill/Certification/Education rows from this
    same config and the corpus becomes authoritative — the frontend uses this
    flag to decide whether the flat Settings fields are still live or should
    show a pointer into the Career-corpus editors instead.
    """
    if not secure_filename(username):
        return jsonify({"error": "Invalid username"}), 400
    config = _load_config(username, configs_dir=current_app.config["CONFIGS_DIR"])
    if not config:
        return jsonify({"error": "User not found"}), 404

    from db.models import Candidate
    from db.session import get_session, init_db

    init_db()
    session = get_session()
    try:
        has_candidate = session.query(Candidate).filter_by(username=username).first() is not None
    finally:
        session.close()

    return jsonify({**config, "needs_onboarding": not has_candidate})


@users_bp.route("/api/users/<username>/config", methods=["PUT"])
def update_config(username: str) -> ResponseReturnValue:
    """Validate and persist one user's full profile config.

    The user must already exist (404 otherwise). A save used to create the config when it was
    missing, which let a page left open on a deleted profile bring that profile back (item
    133); `create_user` is the one route that makes a profile.
    """
    if not secure_filename(username):
        return jsonify({"error": "Invalid username"}), 400
    configs_dir = current_app.config["CONFIGS_DIR"]
    safe_user = _safe_username(username, configs_dir=configs_dir)
    if not safe_user:
        return jsonify({"error": "User not found"}), 404
    config = request.json
    errors = validate_config(config)
    if errors:
        return jsonify({"errors": errors}), 400
    # The profile is looked up again under the lock a delete holds, and written there: a
    # delete that finished since the first check must not have its config written back.
    with provisioning.PROFILE_LOCK:
        still_there = _safe_username(safe_user, configs_dir=configs_dir) is not None
        if still_there:
            _save_config(username, config, configs_dir=configs_dir)
    if not still_there:
        return jsonify({"error": "User not found"}), 404

    # Item 130: the AI calls and the document header read the profile from the candidate
    # row, so the save has to reach it too. One query; nothing is written when the user has
    # no row yet. A failure here answers 500 with the config already saved; saving again
    # converges, because both writes are idempotent.
    from db.session import get_session, init_db
    from web_infra.provisioning import sync_candidate_profile

    init_db()
    session = get_session()
    try:
        if sync_candidate_profile(session, secure_filename(username), config):
            session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

    logger.info("Updated config for: %s", username)
    return jsonify({"ok": True})


@users_bp.route("/api/users/<username>/profile/fetch", methods=["POST"])
def fetch_profile(username: str) -> ResponseReturnValue:
    """PX-02: opt-in scrape of the user's saved profile URLs into the corpus.

    User-triggered by the Settings "Fetch profile content" button — that click
    IS the opt-in act. Reads the SAVED config (linkedin_url / website_url /
    portfolio_urls), runs the deterministic, best-effort
    `scraper.fetch_profile_content` (per-URL cap; `RequestException` swallowed →
    ""), and caches the combined text in `Candidate.online_profile_text`. From
    there `build_context_set_from_db` surfaces it to the LLM via the
    `<candidate_web_presence>` block.

    The network egress happens inside `scraper.py` (already on the PX-08 egress
    allowlist); this route imports no network library. Stored as a DISTINCT
    column from `profile_text` (the β.6 positioning summary) so the scrape can
    never clobber the résumé `basics.summary`.
    """
    from db.session import get_session, init_db
    from scraper import fetch_profile_content

    configs_dir = current_app.config["CONFIGS_DIR"]
    safe_user = _safe_username(username, configs_dir=configs_dir)
    if not safe_user:
        return jsonify({"error": "Invalid or unknown user"}), 400
    # Defensive containment: the config we read must resolve within CONFIGS_DIR.
    config_path = configs_dir / f"{safe_user}.config"
    if not _within(config_path, configs_dir):
        return jsonify({"error": "Invalid config path"}), 403

    config = _load_config(safe_user, configs_dir=configs_dir)
    url_count = sum(
        1
        for u in (
            config.get("linkedin_url", ""),
            config.get("website_url", ""),
            *config.get("portfolio_urls", []),
        )
        if u
    )
    scraped = fetch_profile_content(config)

    init_db()
    session = get_session()
    try:
        candidate = cast(
            "Candidate",
            _get_or_provision_candidate(
                session,
                safe_user,
                configs_dir=configs_dir,
            ),
        )
        candidate.online_profile_text = scraped or None
        session.commit()
    finally:
        session.close()

    logger.info(
        "PX-02 profile fetch for %s: %d chars from %d configured URL(s)",
        safe_user,
        len(scraped),
        url_count,
    )
    return jsonify({"ok": True, "chars": len(scraped), "urls": url_count})


@users_bp.route("/api/candidates/roster", methods=["GET"])
def candidate_roster() -> ResponseReturnValue:
    """Aggregate roster: every candidate's name, latest application, and per-status counts.

    Wave 2 recruiter tier (UX review F-08 candidate roster + F-17 cross-candidate
    pipeline, 2026-07-07). ONE response backs both frontend surfaces instead of an
    N-per-candidate fan-out:

      - the roster picker (F-08) reads `candidates[]` — name, latest
        title/company, and a status-count summary per candidate;
      - the pipeline board (F-17) reads `applications[]` — the flat,
        candidate-tagged list, groupable by status client-side. Each row's
        `pending_proposals` (item 72) is how many AI proposals, over all of
        that application's runs, still wait for review.

    Query-count discipline (mirrors `applications.list_applications`'s
    selectinload + grouped-count pattern; guarded by
    `tests/test_users_routes.py::test_roster_avoids_n_plus_1_query_growth`):
    exactly THREE queries total, regardless of how many candidates or
    applications exist — one `Candidate` fetch by `username IN (...)`, one
    `Application` fetch by `candidate_id IN (...)`, one pending-proposal count
    grouped by application. Everything else (latest-per-candidate, status
    tallies) is derived in Python from those result sets. Config reads (for the
    display name) are bounded, sequential file I/O over the same username list
    `list_users` already globs — not a SQL query, so they don't count against
    the guard.

    Every saved config is a candidate here, even ones with no corpus DB row
    yet (`has_corpus=False`, zero applications) — a recruiter should see a
    freshly-created candidate in the roster immediately, not only after their
    first corpus write.

    `?include_retired=1` (item 131, Pipeline's "Show retired") adds retired
    applications to `applications[]`; every row carries `is_active`. The
    `candidates[]` summary stays live-only. Default off, same three queries.
    """
    from sqlalchemy import ColumnElement, func

    from blueprints.applications import _VALID_APP_STATUSES
    from db.models import Application, ApplicationRun, Candidate, ProposalReview
    from db.session import get_session, init_db

    include_retired = request.args.get("include_retired") in ("1", "true", "yes")
    configs_dir = current_app.config["CONFIGS_DIR"]
    usernames = sorted(p.stem for p in configs_dir.glob("*.config"))
    if not usernames:
        return jsonify({"candidates": [], "applications": []})

    init_db()
    session = get_session()
    try:
        candidate_rows = session.query(Candidate).filter(Candidate.username.in_(usernames)).all()
        candidate_by_username = {c.username: c for c in candidate_rows}
        candidate_ids = [c.id for c in candidate_rows]

        app_rows: list[Application] = []
        pending_by_app: dict[int, int] = {}
        if candidate_ids:
            # Item 131: Pipeline's "Show retired" asks for retired applications too.
            # Same single query either way; the filter is the only difference.
            wanted: list[ColumnElement[bool]] = [Application.candidate_id.in_(candidate_ids)]
            if not include_retired:
                wanted.append(Application.is_active == 1)
            app_rows = (
                session.query(Application)
                .filter(*wanted)
                .order_by(Application.updated_at.desc())
                .all()
            )
            # Item 72: one grouped count for the whole roster, never one per row.
            # An application with nothing pending has no group, so it reads as 0.
            pending_by_app = {
                application_id: count
                for application_id, count in session.query(
                    ApplicationRun.application_id, func.count(ProposalReview.id)
                )
                .join(ProposalReview, ProposalReview.application_run_id == ApplicationRun.id)
                .join(Application, Application.id == ApplicationRun.application_id)
                .filter(*wanted, ProposalReview.decision == "pending")
                .group_by(ApplicationRun.application_id)
            }
    finally:
        session.close()

    # app_rows is globally sorted newest-first, so appending in encounter
    # order preserves per-candidate newest-first order too (stable sort) —
    # apps_by_candidate[cid][0] is that candidate's latest application.
    apps_by_candidate: dict[int, list[Application]] = {}
    for a in app_rows:
        apps_by_candidate.setdefault(a.candidate_id, []).append(a)

    candidates_out = []
    applications_out = []
    for username in usernames:
        config = _load_config(username, configs_dir=configs_dir)
        display_name = (config.get("name") or "").strip() or username
        candidate = candidate_by_username.get(username)
        cand_apps = apps_by_candidate.get(candidate.id, []) if candidate else []
        # The per-candidate summary describes LIVE applications whatever
        # `include_retired` says: a retired application is never a candidate's
        # "latest", and never counted. Only `applications[]` carries retired rows.
        live_apps = [a for a in cand_apps if a.is_active] if include_retired else cand_apps

        status_counts = dict.fromkeys(sorted(_VALID_APP_STATUSES), 0)
        for a in live_apps:
            status_counts[a.status] = status_counts.get(a.status, 0) + 1

        latest = live_apps[0] if live_apps else None
        candidates_out.append(
            {
                "username": username,
                "name": display_name,
                "has_corpus": candidate is not None,
                "total_applications": len(live_apps),
                "status_counts": status_counts,
                "latest_application": (
                    {
                        "id": latest.id,
                        "title": latest.title,
                        "company": latest.company,
                        "status": latest.status,
                        "updated_at": latest.updated_at,
                    }
                    if latest is not None
                    else None
                ),
            }
        )
        for a in cand_apps:
            applications_out.append(
                {
                    "id": a.id,
                    "title": a.title,
                    "company": a.company,
                    "status": a.status,
                    "updated_at": a.updated_at,
                    "jd_url": a.jd_url,
                    "is_active": bool(a.is_active),
                    "pending_proposals": pending_by_app.get(a.id, 0),
                    "candidate_username": username,
                    "candidate_name": display_name,
                }
            )

    return jsonify({"candidates": candidates_out, "applications": applications_out})
