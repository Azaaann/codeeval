from unittest.mock import MagicMock, patch

import pytest

from backend.services.llm import (
    generate_review,
    build_user_message,
    get_prompt_version,
    MAX_DIFF_CHARS,
    LLMServiceError,
    PROMPTS,
)


def test_get_prompt_version_maps_position():
    assert get_prompt_version(0) == 1
    assert get_prompt_version(1) == 2
    assert get_prompt_version(2) == 3


def test_build_user_message_includes_title_and_diff():
    msg = build_user_message("Fix bug", "diff content here")
    assert "Fix bug" in msg
    assert "diff content here" in msg


def test_build_user_message_truncates_long_diffs():
    long_diff = "x" * (MAX_DIFF_CHARS + 1000)
    msg = build_user_message("Title", long_diff)
    assert "[... diff truncated due to length ...]" in msg
    assert len(msg) < MAX_DIFF_CHARS + 500


def test_build_user_message_preserves_short_diffs():
    short_diff = "a small change"
    msg = build_user_message("Title", short_diff)
    assert short_diff in msg
    assert "truncated" not in msg


@patch("backend.services.llm.genai")
def test_generate_review_returns_expected_fields(mock_genai):
    mock_response = MagicMock()
    mock_response.text = "Looks good overall but watch out for null pointer."
    mock_response.usage_metadata.total_token_count = 150

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model

    result = generate_review("Fix NPE", "diff --git a/foo.py", 0)

    assert result["content"] == "Looks good overall but watch out for null pointer."
    assert result["token_count"] == 150
    assert result["prompt_version"] == 1
    assert result["model"] is not None


@patch("backend.services.llm.genai")
def test_generate_review_uses_correct_prompt_for_position(mock_genai):
    mock_response = MagicMock()
    mock_response.text = "Review text"
    mock_response.usage_metadata.total_token_count = 100

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model

    generate_review("Title", "diff", 1)

    mock_genai.GenerativeModel.assert_called_once()
    call_args = mock_genai.GenerativeModel.call_args
    assert call_args[1]["system_instruction"] == PROMPTS[1]


@patch("backend.services.llm.genai")
def test_generate_review_handles_no_usage_metadata(mock_genai):
    mock_response = MagicMock()
    mock_response.text = "Some review"
    mock_response.usage_metadata = None

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model

    result = generate_review("Title", "diff", 0)

    assert result["token_count"] == 0


@patch("backend.services.llm.genai")
def test_generate_review_raises_on_api_error(mock_genai):
    mock_model = MagicMock()
    mock_model.generate_content.side_effect = Exception("Quota exceeded")
    mock_genai.GenerativeModel.return_value = mock_model

    with pytest.raises(LLMServiceError, match="LLM generation failed"):
        generate_review("Title", "diff", 0)


@patch("backend.services.llm.genai")
def test_generate_review_falls_back_to_v1_for_unknown_position(mock_genai):
    mock_response = MagicMock()
    mock_response.text = "Fallback review"
    mock_response.usage_metadata.total_token_count = 50

    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    mock_genai.GenerativeModel.return_value = mock_model

    generate_review("Title", "diff", 99)

    call_args = mock_genai.GenerativeModel.call_args
    assert call_args[1]["system_instruction"] == PROMPTS[0]
