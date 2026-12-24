import json
import sys
from pathlib import Path

import requests

USERNAME = "zohaibtech92"
API_URL = f"https://api.github.com/users/{USERNAME}/repos"
RAW_URL = "https://raw.githubusercontent.com/{user}/{repo}/{branch}/{filename}"
README_NAMES = ["README.md", "readme.md", "README.MD", "README.rst", "README.txt", "README"]

DOCS_DIR = Path("data/docs")
REPOS_FILE = Path("data/repos.json")


def list_public_repos() -> list:
    """Public, non-fork repos of USERNAME. No token is sent, so private repos cannot be reached."""
    repos, page = [], 1
    while True:
        response = requests.get(
            API_URL,
            params={"per_page": 100, "page": page, "type": "owner"},
            headers={"Accept": "application/vnd.github+json"},
            timeout=30,
        )
        if response.status_code == 403 and "rate limit" in response.text.lower():
            sys.exit("GitHub rate limit reached (60 requests per hour without a token). Wait a while and rerun.")
        response.raise_for_status()
        batch = response.json()
        if not batch:
            break
        repos.extend(batch)
        page += 1

    keep = []
    for repo in repos:
        if repo["private"] or repo["fork"]:  # defensive: skip private and forked repos
            continue
        keep.append({
            "name": repo["name"],
            "url": repo["html_url"],
            "description": repo["description"] or "",
            "language": repo["language"] or "",
            "topics": repo.get("topics", []),
            "default_branch": repo["default_branch"],
            "updated_at": repo["updated_at"],
        })
    return sorted(keep, key=lambda r: r["name"])


def fetch_readme(repo: dict):
    """Try the usual README file names on the default branch. Returns (filename, text) or (None, None)."""
    for filename in README_NAMES:
        url = RAW_URL.format(user=USERNAME, repo=repo["name"], branch=repo["default_branch"], filename=filename)
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            response.encoding = "utf-8"
            return filename, response.text
    return None, None


def main():
    repos = list_public_repos()
    print(f"Found {len(repos)} public repositories for {USERNAME}\n")
    print(f"{'repository':<32} {'language':<18} {'README':<10} {'characters':>10}")
    print("-" * 74)

    total_chars, missing = 0, []
    for repo in repos:
        filename, text = fetch_readme(repo)
        if text is None:
            repo["readme_file"], repo["readme_chars"] = None, 0
            missing.append(repo["name"])
            print(f"{repo['name']:<32} {repo['language'] or '-':<18} {'missing':<10} {0:>10}")
            continue
        folder = DOCS_DIR / repo["name"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / filename).write_text(text, encoding="utf-8")
        repo["readme_file"], repo["readme_chars"] = filename, len(text)
        total_chars += len(text)
        print(f"{repo['name']:<32} {repo['language'] or '-':<18} {'found':<10} {len(text):>10,}")

    REPOS_FILE.parent.mkdir(parents=True, exist_ok=True)
    REPOS_FILE.write_text(json.dumps(repos, indent=2), encoding="utf-8")

    print(f"\nREADMEs found: {len(repos) - len(missing)} of {len(repos)}, {total_chars:,} characters in total")
    if missing:
        print("No README: " + ", ".join(missing))
    print(f"Saved {REPOS_FILE} and the README files under {DOCS_DIR}/")


if __name__ == "__main__":
    main()
