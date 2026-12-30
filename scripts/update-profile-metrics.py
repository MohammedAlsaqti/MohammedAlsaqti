import html
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


USERNAME = "MohammedAlsaqti"
API_URL = (
    "https://api.github.com/users/"
    + USERNAME
    + "/repos?type=owner&per_page=100&sort=updated"
)
README_PATH = Path(__file__).resolve().parent.parent / "README.md"
START_MARKER = "<!-- PROFILE_METRICS_START -->"
END_MARKER = "<!-- PROFILE_METRICS_END -->"


def escape_xml(value):
    return html.escape(str(value), quote=True)


def leading_language(repositories):
    totals = {}
    for repository in repositories:
        language = repository.get("language")
        if language:
            totals[language] = totals.get(language, 0) + 1

    if not totals:
        return "—"
    return sorted(totals.items(), key=lambda item: (-item[1], item[0]))[0][0]


def render_metrics(repositories, updated_at):
    repo_count = str(len(repositories)).zfill(2)
    star_count = str(
        sum(repository.get("stargazers_count", 0) for repository in repositories)
    ).zfill(2)
    language = escape_xml(leading_language(repositories))
    sync_date = escape_xml(updated_at)

    return """<p align="center">
  <code>{repo_count}</code> PUBLIC PROJECTS &nbsp;·&nbsp;
  <code>{star_count}</code> STARS &nbsp;·&nbsp;
  <code>{language}</code> LEADING LANGUAGE
</p>
<p align="center"><sub>PUBLIC REPOSITORIES &nbsp;·&nbsp; LAST SYNC {sync_date} UTC</sub></p>""".format(
        repo_count=repo_count, star_count=star_count, language=language, sync_date=sync_date
    )


def replace_metrics(readme, metrics):
    if readme.count(START_MARKER) != 1 or readme.count(END_MARKER) != 1:
        raise RuntimeError("README must contain exactly one pair of profile metric markers.")

    start = readme.index(START_MARKER) + len(START_MARKER)
    end = readme.index(END_MARKER)
    if start > end:
        raise RuntimeError("README profile metric markers are out of order.")

    return readme[:start] + "\n" + metrics + "\n" + readme[end:]


def fetch_public_repositories():
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "MohammedAlsaqti-profile-metrics",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    repositories = []
    page = 1
    while True:
        request = Request(API_URL + "&page=" + str(page), headers=headers)
        try:
            with urlopen(request, timeout=30) as response:
                page_repositories = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            raise RuntimeError(
                "GitHub API request failed: {} {}".format(error.code, error.reason)
            ) from error
        except URLError as error:
            raise RuntimeError("Could not reach the GitHub API: {}".format(error.reason)) from error

        if not isinstance(page_repositories, list):
            raise RuntimeError("GitHub API returned an unexpected repository list.")

        for repository in page_repositories:
            owner = repository.get("owner") or {}
            if (
                owner.get("login", "").lower() == USERNAME.lower()
                and repository.get("name", "").lower() != USERNAME.lower()
                and not repository.get("fork")
            ):
                repositories.append(repository)

        if len(page_repositories) < 100:
            return repositories
        page += 1


def main():
    repositories = fetch_public_repositories()
    updated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    readme = README_PATH.read_text(encoding="utf-8")
    updated_readme = replace_metrics(readme, render_metrics(repositories, updated_at))
    README_PATH.write_text(updated_readme, encoding="utf-8")
    print(
        "Updated public profile metrics for {}: {} repositories.".format(
            USERNAME, len(repositories)
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Could not refresh profile metrics: {}".format(error))
        raise
