import logging

from github import Github

from backend.config import settings

logger = logging.getLogger(__name__)


class GitHubServiceError(Exception):
    pass


class PRNotFoundError(GitHubServiceError):
    pass


def fetch_pr_data(repo: str, pr_number: int) -> dict:
    try:
        g = Github(settings.GITHUB_TOKEN)
        repository = g.get_repo(repo)
        pr = repository.get_pull(pr_number)

        files = pr.get_files()
        additions = sum(f.additions for f in files)

        files = pr.get_files()
        deletions = sum(f.deletions for f in files)

        files = pr.get_files()
        diff_parts = []
        for f in files:
            if f.patch:
                diff_parts.append(f"diff --git a/{f.filename} b/{f.filename}\n{f.patch}")

        diff = "\n".join(diff_parts)

        return {
            "repo": repo,
            "pr_number": pr_number,
            "title": pr.title,
            "author": pr.user.login,
            "base_branch": pr.base.ref,
            "head_branch": pr.head.ref,
            "diff": diff,
            "files_changed": pr.changed_files,
            "additions": additions,
            "deletions": deletions,
            "pr_url": pr.html_url,
            "merged_at": pr.merged_at,
        }
    except Exception as e:
        logger.error("Failed to fetch PR %s#%d: %s", repo, pr_number, e)
        raise GitHubServiceError(f"Failed to fetch PR {repo}#{pr_number}: {e}") from e
