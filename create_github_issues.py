#!/usr/bin/env python3
"""
KiddoTodo — GitHub repo + issues creator
-----------------------------------------
Creates the GitHub repository, epic labels, and all issues from tickets.md.

Usage:
  1. Generate a GitHub personal access token with `repo` scope:
     https://github.com/settings/tokens/new
  2. Run:
     GITHUB_TOKEN=ghp_yourtoken python3 create_github_issues.py

Optional env vars:
  GITHUB_USER   – your GitHub username (default: auto-detected from token)
  REPO_NAME     – repository name (default: kiddotodo)
  REPO_PRIVATE  – set to "true" to make the repo private (default: true)
"""

import json
import os
import re
import sys
import time
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

TOKEN = os.environ.get("GITHUB_TOKEN", "")
REPO_NAME = os.environ.get("REPO_NAME", "kiddotodo")
REPO_PRIVATE = os.environ.get("REPO_PRIVATE", "true").lower() == "true"
TICKETS_FILE = os.path.join(os.path.dirname(__file__), "tickets.md")

API_BASE = "https://api.github.com"
RATE_LIMIT_PAUSE = 0.8  # seconds between API calls to avoid secondary rate limits

# ---------------------------------------------------------------------------
# Epic label colours
# ---------------------------------------------------------------------------

EPIC_COLOURS = {
    "EPIC-01": "0075ca",  # blue
    "EPIC-02": "e4e669",  # yellow
    "EPIC-03": "d93f0b",  # red-orange
    "EPIC-04": "0e8a16",  # green
    "EPIC-05": "6f42c1",  # purple
    "EPIC-06": "f9d0c4",  # pink
    "EPIC-07": "fef2c0",  # light yellow
    "EPIC-08": "c2e0c6",  # light green
    "EPIC-09": "bfd4f2",  # light blue
    "EPIC-10": "d4c5f9",  # lavender
}

PRIORITY_COLOURS = {
    "Critical": "b60205",
    "High":     "e11d48",
    "Medium":   "f97316",
    "Low":      "84cc16",
}

TYPE_COLOURS = {
    "Task":  "ededed",
    "Story": "a2eeef",
    "Bug":   "d73a4a",
}

# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class Issue:
    key: str            # e.g. KT-001
    title: str
    epic: str           # e.g. EPIC-01
    epic_name: str
    issue_type: str     # Task / Story / Bug
    priority: str       # Critical / High / Medium / Low
    body: str
    labels: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# GitHub API helpers
# ---------------------------------------------------------------------------

def gh_request(method: str, path: str, payload: Optional[dict] = None) -> dict:
    url = f"{API_BASE}{path}"
    data = json.dumps(payload).encode() if payload else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
            "User-Agent": "kiddotodo-setup-script",
        },
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"  ✗ HTTP {e.code} on {method} {path}: {body[:200]}")
        raise


def get_authenticated_user() -> str:
    user = gh_request("GET", "/user")
    return user["login"]


def create_repo(owner: str) -> str:
    """Creates the repo and returns its full name (owner/repo)."""
    print(f"\n→ Creating repository '{REPO_NAME}' under '{owner}'...")
    try:
        result = gh_request("POST", "/user/repos", {
            "name": REPO_NAME,
            "description": "KiddoTodo — gamified family todo app for iOS",
            "private": REPO_PRIVATE,
            "has_issues": True,
            "has_projects": False,
            "has_wiki": False,
            "auto_init": True,
        })
        full_name = result["full_name"]
        print(f"  ✓ Repository created: https://github.com/{full_name}")
        return full_name
    except urllib.error.HTTPError:
        # Might already exist — try to fetch it
        result = gh_request("GET", f"/repos/{owner}/{REPO_NAME}")
        full_name = result["full_name"]
        print(f"  ℹ Repo already exists: https://github.com/{full_name}")
        return full_name


def create_label(repo: str, name: str, colour: str, description: str = "") -> None:
    time.sleep(RATE_LIMIT_PAUSE)
    try:
        gh_request("POST", f"/repos/{repo}/labels", {
            "name": name,
            "color": colour,
            "description": description,
        })
        print(f"  ✓ Label: {name}")
    except urllib.error.HTTPError:
        print(f"  ℹ Label already exists (skipped): {name}")


def create_issue(repo: str, issue: Issue) -> int:
    time.sleep(RATE_LIMIT_PAUSE)
    result = gh_request("POST", f"/repos/{repo}/issues", {
        "title": f"[{issue.key}] {issue.title}",
        "body": issue.body,
        "labels": issue.labels,
    })
    number = result["number"]
    print(f"  ✓ #{number:>3}  [{issue.key}] {issue.title}")
    return number


# ---------------------------------------------------------------------------
# Markdown parser
# ---------------------------------------------------------------------------

def parse_tickets(path: str) -> tuple[dict[str, str], list[Issue]]:
    """
    Returns (epics dict {EPIC-XX: name}, list of Issue).
    """
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Collect epic names
    epics: dict[str, str] = {}
    for m in re.finditer(r"^## (EPIC-\d+): (.+)$", content, re.MULTILINE):
        epics[m.group(1)] = m.group(2).strip()

    issues: list[Issue] = []

    # Split into per-ticket blocks
    # Each ticket starts with "### KT-XXX: ..."
    ticket_blocks = re.split(r"(?=^### KT-)", content, flags=re.MULTILINE)

    for block in ticket_blocks:
        header_match = re.match(r"^### (KT-\d+): (.+)$", block, re.MULTILINE)
        if not header_match:
            continue

        key = header_match.group(1)
        title = header_match.group(2).strip()

        # Extract meta line: **Type:** X | **Priority:** Y | **Epic:** Z
        type_match = re.search(r"\*\*Type:\*\*\s*(\w+)", block)
        priority_match = re.search(r"\*\*Priority:\*\*\s*(\w+)", block)
        epic_match = re.search(r"\*\*Epic:\*\*\s*(EPIC-\d+)", block)

        issue_type = type_match.group(1) if type_match else "Task"
        priority = priority_match.group(1) if priority_match else "Medium"
        epic_id = epic_match.group(1) if epic_match else "EPIC-01"
        epic_name = epics.get(epic_id, epic_id)

        # Build body — strip the title line but keep everything else
        body_lines = block.split("\n")[1:]  # drop the ### heading line
        body = "\n".join(body_lines).strip()

        # Prepend a metadata badge block
        badge_section = (
            f"**Epic:** {epic_id} — {epic_name}  \n"
            f"**Type:** {issue_type} | **Priority:** {priority}\n\n"
            "---\n\n"
        )
        # Remove the duplicate meta line from the body (the **Type:** | **Priority:** line)
        body = re.sub(r"\*\*Type:\*\*.*\n", "", body).strip()
        full_body = badge_section + body

        labels = [
            epic_id,
            f"priority:{priority.lower()}",
            f"type:{issue_type.lower()}",
        ]

        issues.append(Issue(
            key=key,
            title=title,
            epic=epic_id,
            epic_name=epic_name,
            issue_type=issue_type,
            priority=priority,
            body=full_body,
            labels=labels,
        ))

    return epics, issues


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    if not TOKEN:
        print("Error: GITHUB_TOKEN environment variable is not set.")
        print("Generate one at https://github.com/settings/tokens/new (needs 'repo' scope)")
        sys.exit(1)

    if not os.path.exists(TICKETS_FILE):
        print(f"Error: tickets.md not found at {TICKETS_FILE}")
        sys.exit(1)

    print("KiddoTodo GitHub Setup")
    print("=" * 40)

    # 1. Authenticate
    print("\n→ Authenticating...")
    owner = get_authenticated_user()
    print(f"  ✓ Authenticated as: {owner}")

    # 2. Create repo
    repo = create_repo(owner)

    # 3. Parse tickets
    print("\n→ Parsing tickets.md...")
    epics, issues = parse_tickets(TICKETS_FILE)
    print(f"  ✓ Found {len(epics)} epics and {len(issues)} issues")

    # 4. Create labels
    print("\n→ Creating labels...")

    # Epic labels
    for epic_id, epic_name in epics.items():
        colour = EPIC_COLOURS.get(epic_id, "ededed")
        create_label(repo, epic_id, colour, epic_name)

    # Priority labels
    for priority, colour in PRIORITY_COLOURS.items():
        create_label(repo, f"priority:{priority.lower()}", colour, f"{priority} priority")

    # Type labels
    for t, colour in TYPE_COLOURS.items():
        create_label(repo, f"type:{t.lower()}", colour, f"Issue type: {t}")

    # 5. Create issues
    print(f"\n→ Creating {len(issues)} issues (this will take ~{int(len(issues) * RATE_LIMIT_PAUSE)}s)...")
    created = 0
    failed = 0
    for issue in issues:
        try:
            create_issue(repo, issue)
            created += 1
        except Exception as e:
            print(f"  ✗ Failed to create [{issue.key}]: {e}")
            failed += 1

    # 6. Summary
    print("\n" + "=" * 40)
    print(f"Done! {created} issues created, {failed} failed.")
    print(f"→ https://github.com/{repo}/issues")


if __name__ == "__main__":
    main()
