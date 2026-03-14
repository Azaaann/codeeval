from unittest.mock import MagicMock, patch

import pytest

from backend.services.github import fetch_pr_data, GitHubServiceError


@pytest.fixture
def mock_pr():
    pr = MagicMock()
    pr.title = "Fix memory leak in worker pool"
    pr.user.login = "octocat"
    pr.base.ref = "main"
    pr.head.ref = "fix/memory-leak"
    pr.changed_files = 2
    pr.html_url = "https://github.com/test/repo/pull/42"
    pr.merged_at = None
    return pr


@pytest.fixture
def mock_file():
    f = MagicMock()
    f.additions = 10
    f.deletions = 3
    f.filename = "src/worker.py"
    f.patch = "@@ -1,5 +1,7 @@\n+import gc\n def run():\n-    pass\n+    gc.collect()"
    return f


@patch("backend.services.github.Github")
def test_fetch_pr_data_returns_correct_structure(mock_github_class, mock_pr, mock_file):
    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_pr.get_files.return_value = [mock_file]
    mock_github_class.return_value.get_repo.return_value = mock_repo

    result = fetch_pr_data("test/repo", 42)

    assert result["repo"] == "test/repo"
    assert result["pr_number"] == 42
    assert result["title"] == "Fix memory leak in worker pool"
    assert result["author"] == "octocat"
    assert result["base_branch"] == "main"
    assert result["head_branch"] == "fix/memory-leak"
    assert result["files_changed"] == 2
    assert result["additions"] == 10
    assert result["deletions"] == 3
    assert "src/worker.py" in result["diff"]


@patch("backend.services.github.Github")
def test_fetch_pr_data_with_no_patch(mock_github_class, mock_pr):
    no_patch_file = MagicMock()
    no_patch_file.additions = 0
    no_patch_file.deletions = 0
    no_patch_file.filename = "binary.png"
    no_patch_file.patch = None
    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_pr.get_files.return_value = [no_patch_file]
    mock_github_class.return_value.get_repo.return_value = mock_repo

    result = fetch_pr_data("test/repo", 42)

    assert result["diff"] == ""


@patch("backend.services.github.Github")
def test_fetch_pr_data_with_multiple_files(mock_github_class, mock_pr, mock_file):
    file2 = MagicMock()
    file2.additions = 5
    file2.deletions = 1
    file2.filename = "tests/test_worker.py"
    file2.patch = "@@ -0,0 +1,5 @@\n+def test_gc():\n+    pass"

    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_pr.get_files.return_value = [mock_file, file2]
    mock_github_class.return_value.get_repo.return_value = mock_repo

    result = fetch_pr_data("test/repo", 42)

    assert "src/worker.py" in result["diff"]
    assert "tests/test_worker.py" in result["diff"]


@patch("backend.services.github.Github")
def test_fetch_pr_data_raises_on_api_error(mock_github_class):
    mock_github_class.return_value.get_repo.side_effect = Exception("API rate limit")

    with pytest.raises(GitHubServiceError, match="Failed to fetch PR"):
        fetch_pr_data("test/repo", 999)


@patch("backend.services.github.Github")
def test_fetch_pr_data_preserves_merged_at(mock_github_class, mock_pr, mock_file):
    from datetime import datetime, timezone

    merged_time = datetime(2024, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
    mock_pr.merged_at = merged_time
    mock_repo = MagicMock()
    mock_repo.get_pull.return_value = mock_pr
    mock_pr.get_files.return_value = [mock_file]
    mock_github_class.return_value.get_repo.return_value = mock_repo

    result = fetch_pr_data("test/repo", 42)

    assert result["merged_at"] == merged_time
