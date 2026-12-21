# Template Version: v1
# script_name : 1797870185752633849_mcpdb-hproxy-link-oxylabs-mcp
# phrase : mcpdb-hproxy-link-oxylabs-mcp
# Execute with make exe-changeset 1797870185752633849_mcpdb-hproxy-link-oxylabs-mcp
#
# Edits the Oxylabs MCP page:
# https://hexmos.com/freedevtools/mcp/official-servers/oxylabs--oxylabs-mcp/
#
# 1. Paid link insertion for HProxy (invoice 0035, $40).
#    Link: https://hproxy.com/proxies-for-ai-agents
#    Anchor: proxies for AI agents
#    The link is permanent and dofollow, with no "sponsored" or "ad" mark.
#    One paragraph goes after the table of the "Why Oxylabs MCP?" section.
# 2. Fix the badge row at the top. It showed raw markdown text. It becomes HTML.
# 3. Fix the "Environment variables" table. It showed raw pipe text. It becomes a table.
# 4. Fix the three "- If only ..." lines under that table. They ran together. They become a list.
#
# Every step checks first and skips itself if it is already done,
# so it is safe to run twice.

## Predifned Imports and Functions
import os

# Shortname of the db.
# This should be same as the db.toml file.
DB_SHORT_NAME = "mcpdb"
import re
import sys
import sqlite3

# Add the parent directory (frontend/changeset) to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

## Import Common Functions
try:
    from changeset import db_upload, download_latest_db, bump_db_version
except ImportError as e:
    print(f"Error importing changeset: {e}")
    sys.exit(1)

PAGE_KEY = "oxylabs--oxylabs-mcp"

# ---- Step 1: HProxy link ----
LINK_URL = "https://hproxy.com/proxies-for-ai-agents"
HEADING_MARKER = 'id="why-oxylabs-mcp"'
NEW_PARAGRAPH = (
    '\n<p>Building other agent workflows that also need proxies? '
    'HProxy offers residential <a href="https://hproxy.com/proxies-for-ai-agents">'
    'proxies for AI agents</a>.</p>'
)

# ---- Step 2: badge row ----
BADGE_START = "[![smithery badge]"
BADGE_END = "coverage-badge.svg)"
A_ATTRS = 'rel="noopener noreferrer" target="_blank"'
BADGES_HTML = (
    f'<a href="https://smithery.ai/server/@oxylabs/oxylabs-mcp" {A_ATTRS}>'
    '<img alt="smithery badge" src="https://smithery.ai/badge/@oxylabs/oxylabs-mcp"/></a>\n'
    f'<a href="https://pypi.org/project/oxylabs-mcp/" {A_ATTRS}>'
    '<img alt="pypi package" src="https://img.shields.io/pypi/v/oxylabs-mcp?color=%2334D058&amp;label=pypi%20package"/></a>\n'
    f'<a href="https://discord.gg/Pds3gBmKMH" {A_ATTRS}>'
    '<img alt="Discord" src="https://img.shields.io/badge/Discord-join-5865F2?logo=discord&amp;logoColor=white"/></a>\n'
    f'<a href="https://github.com/oxylabs/oxylabs-mcp/blob/main/LICENSE" {A_ATTRS}>'
    '<img alt="Licence" src="https://img.shields.io/badge/license-MIT-blue.svg"/></a>\n'
    f'<a href="https://mseep.ai/app/f6a9c0bc-83a6-4f78-89d9-f2cec4ece98d" {A_ATTRS}>'
    '<img alt="Verified on MseeP" src="https://mseep.ai/badge.svg"/></a>\n'
    '<img alt="Coverage badge" src="https://raw.githubusercontent.com/oxylabs/oxylabs-mcp/coverage/coverage-badge.svg"/>'
)

# ---- Step 3: environment variables table ----
ENV_INTRO = "<p>Oxylabs MCP server supports the following environment variables:\n"
ENV_AFTER = "</p>\n<p>Based on provided credentials"


def step_link(readme):
    if LINK_URL in readme:
        print("Step 1: the HProxy link is already on the page. Skipped.")
        return readme, False
    heading_at = readme.find(HEADING_MARKER)
    if heading_at == -1:
        raise ValueError("Could not find the 'Why Oxylabs MCP?' heading.")
    table_end = readme.find("</table>", heading_at)
    if table_end == -1:
        raise ValueError("Could not find the table after the heading.")
    insert_at = table_end + len("</table>")
    print("Step 1: inserted the HProxy paragraph.")
    return readme[:insert_at] + NEW_PARAGRAPH + readme[insert_at:], True


def step_badges(readme):
    start = readme.find(BADGE_START)
    if start == -1:
        print("Step 2: no markdown badge row found. Skipped.")
        return readme, False
    end = readme.find(BADGE_END, start)
    if end == -1:
        raise ValueError("Found the badge row start but not its end.")
    end += len(BADGE_END)
    print("Step 2: replaced the markdown badge row with HTML.")
    return readme[:start] + BADGES_HTML + readme[end:], True


def step_env_table(readme):
    start = readme.find(ENV_INTRO)
    if start == -1:
        print("Step 3: no raw environment variables text found. Skipped.")
        return readme, False
    rows_start = start + len(ENV_INTRO)
    rows_end = readme.find(ENV_AFTER, rows_start)
    if rows_end == -1:
        raise ValueError("Found the environment variables intro but not its end.")
    raw_rows = [r for r in readme[rows_start:rows_end].split("\n") if r.strip()]

    parsed = []
    for row in raw_rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if all(re.fullmatch(r"-+", c) for c in cells):
            continue  # the |----|----| line
        parsed.append(cells)
    if len(parsed) < 2 or any(len(r) != 3 for r in parsed):
        raise ValueError(f"Unexpected environment variables rows: {parsed}")

    head, body = parsed[0], parsed[1:]
    html = (
        "<p>Oxylabs MCP server supports the following environment variables:</p>\n"
        "<table>\n<thead>\n<tr>\n"
        + "".join(f"<th>{c}</th>\n" for c in head)
        + "</tr>\n</thead>\n<tbody>\n"
        + "".join(
            "<tr>\n" + "".join(f"<td>{c}</td>\n" for c in r) + "</tr>\n" for r in body
        )
        + "</tbody>\n</table>\n<p>Based on provided credentials"
    )
    end = rows_end + len(ENV_AFTER)
    print("Step 3: replaced the raw environment variables text with a table.")
    return readme[:start] + html + readme[end:], True


def step_env_list(readme):
    m = re.search(
        r"(<p>Based on provided credentials[^\n]*:)\n((?:- [^\n]*\n?)+)</p>", readme
    )
    if m is None:
        print("Step 4: no run-together list found. Skipped.")
        return readme, False
    items = [ln[2:].rstrip(";.").strip() for ln in m.group(2).strip().split("\n")]
    html = (
        m.group(1) + "</p>\n<ul>\n"
        + "".join(f"<li>{i}</li>\n" for i in items)
        + "</ul>"
    )
    print("Step 4: turned the run-together lines into a list.")
    return readme[: m.start()] + html + readme[m.end():], True


def update_db(db_path):
    """
    Update Stage:
    Apply the four page edits to the readme of the Oxylabs MCP page.
    """
    print(f"Executing update_db for {db_path}...")
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        rows = conn.execute(
            "SELECT readme_content FROM mcp_pages WHERE key = ?", (PAGE_KEY,)
        ).fetchall()
        if len(rows) != 1:
            print(f"Expected exactly 1 row for key {PAGE_KEY}, found {len(rows)}.")
            return False

        readme = rows[0][0] or ""
        changed = False
        for step in (step_link, step_badges, step_env_table, step_env_list):
            readme, did = step(readme)
            changed = changed or did

        if not changed:
            print("Nothing to change.")
            return True

        cur = conn.execute(
            "UPDATE mcp_pages SET readme_content = ? WHERE key = ?",
            (readme, PAGE_KEY),
        )
        if cur.rowcount != 1:
            print(f"Expected to update 1 row, updated {cur.rowcount}.")
            conn.rollback()
            return False
        conn.commit()
        return True
    except (sqlite3.Error, ValueError) as e:
        print(f"Failed to execute update: {e}")
        return False
    finally:
        if conn is not None:
            conn.close()


def main():
    # 1. Check Status of DB & Download latest
    db_path, err = download_latest_db(DB_SHORT_NAME)
    if err:
        print(err)
        return
    print(f"Downloaded latest db: {db_path}")

    # 2. Update DB
    update_success = update_db(db_path)
    if not update_success:
        print("Update failed.")
        return

    # 3. Bump the version (updates db.toml) and upload the new file
    new_db_name, msg = bump_db_version(db_path)
    if not new_db_name:
        print("Version bump failed. Nothing was uploaded.")
        return
    print(msg)
    db_upload(new_db_name)

    print("\nChangeset execution completed successfully.")


if __name__ == "__main__":
    main()
