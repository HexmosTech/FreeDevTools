# script_name : 1798364647890506100_ipm-db-add-topic-repos
# phrase : ipm-db-add-topic-repos
"""Add the entries in the .json file next to this script to the Installerpedia database.

The server writes to the live database, so run this against it on the server:
    python3 1798364647890506100_ipm-db-add-topic-repos.py /path/to/ipm-db-vN.db

Existing rows stay as they are (INSERT OR IGNORE), so a second run adds nothing.
This script does not update the search index. Publish the database afterwards with
the ipm-db daily backup changeset.
"""

import datetime
import hashlib
import json
import os
import sqlite3
import sys

DATA_FILE = os.path.splitext(os.path.abspath(__file__))[0] + ".json"


def hash_string(text):
    """Same value as hashStringToInt64 in cmd/server/ipm_insert_repo.go."""
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big", signed=True)


def dump(value):
    return json.dumps(value, ensure_ascii=False) if value else ""


def insert(db_path, entries):
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # mode=rw: fail on a wrong path instead of creating an empty database
    conn = sqlite3.connect(f"file:{db_path}?mode=rw", uri=True, timeout=60)
    added = 0
    with conn:  # one transaction
        for e in entries:
            slug = e["repo"].lower().replace("/", "-")
            added += conn.execute(
                """INSERT OR IGNORE INTO ipm_data (
                       slug_hash, repo, repo_slug, repo_type, category_hash,
                       has_installation, is_deleted, prerequisites,
                       installation_methods, post_installation, resources_of_interest,
                       description, stars, keywords, updated_at
                   ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    hash_string(slug), e["repo"], slug, e["repo_type"], hash_string(e["repo_type"]),
                    e["has_installation"], dump(e["prerequisites"]), dump(e["installation_methods"]),
                    dump(e["post_installation"]), dump(e["resources_of_interest"]),
                    e["description"], e["stars"], dump(e["keywords"]), now,
                ),
            ).rowcount
        for category in sorted({e["repo_type"] for e in entries}):
            conn.execute(
                """INSERT INTO ipm_category (category_hash, repo_type, repo_count, updated_at)
                   SELECT category_hash, repo_type, COUNT(*), ? FROM ipm_data
                   WHERE is_deleted = 0 AND category_hash = ?
                   GROUP BY category_hash
                   ON CONFLICT(category_hash) DO UPDATE SET
                       repo_count=excluded.repo_count, updated_at=excluded.updated_at""",
                (now, hash_string(category)),
            )
        conn.execute(
            """INSERT INTO overview (id, total_count, last_updated_at)
               SELECT 1, COUNT(*), ? FROM ipm_data WHERE is_deleted = 0
               ON CONFLICT(id) DO UPDATE SET
                   total_count=excluded.total_count, last_updated_at=excluded.last_updated_at""",
            (now,),
        )
    conn.close()
    return added


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(f"usage: {sys.argv[0]} <path to ipm db>")
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)
    print(f"added {insert(sys.argv[1], data)} of {len(data)} entries")
