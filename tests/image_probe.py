"""What the container image can say about itself. Run INSIDE it; `image_check.py` pipes this file in.

    docker run --rm -i --network none <image> python - <path> [<path> ...] < tests/image_probe.py

Prints one line, `IMAGE_PROBE=<json>`, and judges nothing: `image_check.probe_failures` does. The
paths are names under `/app` that must not be there; the ones that are come back in `leaked`.

The searches go through `blueprints.assistant._build_sources`, the function the assistant itself
calls, so an index that is present but not usable shows up as no hits.
"""

from __future__ import annotations

import json
import os
import sys
from importlib import metadata
from pathlib import Path
from typing import Any

#: A name the code has many times over, so every working search finds it.
QUERY = "_safe_username"


def probe(root: Path, must_be_absent: list[str]) -> dict[str, Any]:
    from blueprints.assistant import _build_sources
    from recall.models import Scope, Tier

    index = root / "db" / "vector_index"
    chunks = index / "chunks.json"
    listing = index / "shipped_files.txt"
    scope = Scope(allow_dev=True, enabled_tiers=frozenset(Tier))
    return {
        "uid": getattr(os, "getuid", lambda: -1)(),
        "index_files": sorted(p.name for p in index.iterdir()) if index.is_dir() else [],
        "chunks": json.loads(chunks.read_text("utf-8"))["count"] if chunks.is_file() else 0,
        "listed": len(listing.read_text("utf-8").splitlines()) if listing.is_file() else 0,
        "hits": {s.source_id: len(s.search(QUERY, scope)) for s in _build_sources([])},
        "leaked": [rel for rel in must_be_absent if (root / rel).exists()],
        "installed": {d.metadata["Name"]: d.version for d in metadata.distributions()},
    }


if __name__ == "__main__":
    print("IMAGE_PROBE=" + json.dumps(probe(Path.cwd(), sys.argv[1:])))
