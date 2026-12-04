#!/usr/bin/env python3
"""List projects that may belong in the Builder project catalog and aren't in it.

Read-only. It changes no file but the report it is asked to write, and it opens
no issue or pull request. Sources:

- the public repositories of each owner in OWNERS (every page of the list),
  counted as Builder projects when their root holds two of BUILDER-SPEC.md,
  SECOND-ORDER.md and TRIAGE.md;
- public code anywhere on GitHub holding a string that exists only in Builder's
  template (code search; needs a token), confirmed by the same root files;
- the games and tools lists on the author's site, one card per project.

Each candidate is matched against docs/builder-projects.json by id, by its name
made into a slug, and by the path of its link and evidence URLs. What doesn't
match is listed for a person to check: Builder evidence, credit and permission
come before a row is added (docs/project-catalog.md). A source that can't be
read makes the report INCOMPLETE and the exit status 2; an unread source is
never taken as an empty one.

    python3 scripts/catalog_discover.py [--out FILE]
    GITHUB_TOKEN=... python3 scripts/catalog_discover.py      # code search and a higher rate limit
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date
from html import unescape
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
OWNERS = ["sgilson7", "ptonkle"]
SITE_LISTS = ["https://sgilson7.github.io/games/", "https://sgilson7.github.io/tools/"]
FINGERPRINTS = ['"sgilson7/builder-setting"', '"declared off-origin feature"', '"check-style-leak"']
ROOT_FILES = {"BUILDER-SPEC.md", "SECOND-ORDER.md", "TRIAGE.md"}
NOT_PROJECTS = {"builder-setting", "chum-collection"}   # Builder itself, and a site grouping of four games
API = "https://api.github.com/"


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def fetch(url, token=None, accept="application/vnd.github+json"):
    req = urllib.request.Request(url, headers={"User-Agent": "builder-catalog-discover", "Accept": accept})
    if token and url.startswith(API):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def api(path, token):
    return json.loads(fetch(API + path, token))


def known_keys(projects):
    """Every name a registry entry answers to."""
    keys = {}
    for p in projects:
        names = {p["id"], slug(p["name"])}
        for u in [p["link"], *p["evidence"]]:
            if u:
                parts = [x for x in urlparse(u).path.split("/") if x and not x.endswith(".html")]
                if parts and parts[-1] not in ("games", "tools", "projects", "journal"):
                    names.add(slug(parts[-1]))
                if urlparse(u).netloc == "github.com" and len(parts) >= 2:
                    names.add(slug(parts[1]))
        for n in names:
            keys[n] = p["id"]
    return keys


def owner_repos(owner, token, problems):
    repos, page = [], 1
    while True:
        try:
            batch = api(f"users/{owner}/repos?type=owner&per_page=100&page={page}", token)
        except (urllib.error.URLError, OSError, ValueError) as e:
            problems.append(f"the repository list of {owner}, page {page}: {e}")
            return repos
        repos += [r for r in batch if not r.get("fork") and not r.get("private")]
        if len(batch) < 100:
            return repos
        page += 1


def is_builder(full, token, problems):
    try:
        root = {x["name"] for x in api(f"repos/{full}/contents", token)}
    except urllib.error.HTTPError as e:
        if e.code == 404:       # an empty repository has no contents
            return False
        problems.append(f"the root of {full}: {e}")
        return False
    except (urllib.error.URLError, OSError, ValueError) as e:
        problems.append(f"the root of {full}: {e}")
        return False
    return len(ROOT_FILES & root) >= 2


def outside_repos(token, problems):
    if not token:
        problems.append("code search for outside repositories (it needs GITHUB_TOKEN)")
        return set()
    found = set()
    for q in FINGERPRINTS:
        try:
            items = api("search/code?per_page=100&q=" + urllib.request.quote(q), token).get("items", [])
        except (urllib.error.URLError, OSError, ValueError) as e:
            problems.append(f"code search for {q}: {e}")
            continue
        found |= {i["repository"]["full_name"] for i in items
                  if i["repository"]["owner"]["login"].lower() not in {o.lower() for o in OWNERS}}
        time.sleep(7)  # code search allows ten requests a minute
    return found


def site_cards(url, problems):
    try:
        page = fetch(url, accept="text/html")
    except (urllib.error.URLError, OSError) as e:
        problems.append(f"{url}: {e}")
        return []
    cards = re.findall(r'<h3 id="([a-z0-9-]+)-name">([^<]*)</h3>', page)
    if not cards:
        problems.append(f"{url}: no project cards found (has the page's markup changed?)")
    return [(s, unescape(n)) for s, n in cards if s not in NOT_PROJECTS]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", help="also write the report to this file")
    args = ap.parse_args()
    token = os.environ.get("GITHUB_TOKEN") or None
    projects = json.loads((ROOT / "docs" / "builder-projects.json").read_text())["projects"]
    keys = known_keys(projects)
    problems, rows, checked = [], [], []

    for owner in OWNERS:
        repos = owner_repos(owner, token, problems)
        checked.append(f"{len(repos)} public repositories of {owner}")
        for r in repos:
            if r["name"] in NOT_PROJECTS or slug(r["name"]) in keys:
                continue
            if is_builder(r["full_name"], token, problems):
                rows.append((r["full_name"], "Builder files at its root", r.get("homepage") or r["html_url"]))
    outside = outside_repos(token, problems)
    checked.append(f"code search for {len(FINGERPRINTS)} template strings ({len(outside)} outside repositories)")
    for full in sorted(outside):
        if slug(full.split("/")[1]) in keys:
            continue
        if is_builder(full, token, problems):
            rows.append((full, "outside repository with Builder files at its root", f"https://github.com/{full}"))
    for url in SITE_LISTS:
        cards = site_cards(url, problems)
        checked.append(f"{len(cards)} cards on {url}")
        for s, name in cards:
            if s not in keys and slug(name) not in keys:
                rows.append((name, f"listed on {url}", url))

    lines = [f"# Builder catalog discovery, {date.today().isoformat()}", "",
             f"Registry: {len(projects)} entries. Sources read: " + "; ".join(checked) + ".", ""]
    if problems:
        lines += ["**INCOMPLETE.** These sources couldn't be read, so a project there may be missing below:", ""]
        lines += [f"- {p}" for p in problems] + [""]
    if rows:
        lines += ["Candidates not in the registry. Check Builder evidence, credit and permission before adding one.", "",
                  "| Candidate | Why it's listed | Where |", "| --- | --- | --- |"]
        lines += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    else:
        lines.append("No candidates outside the registry.")
    report = "\n".join(lines) + "\n"
    print(report)
    if args.out:
        Path(args.out).write_text(report)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(report)
    return 2 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
