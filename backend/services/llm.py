import logging
import time

import httpx

from backend.config import settings

logger = logging.getLogger(__name__)

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

PROMPT_V1 = (
    "You are a senior software engineer doing a code review. Focus on correctness, edge cases, "
    "and clear feedback. Be direct. Do not praise unnecessarily."
)

PROMPT_V2 = (
    "You are a senior engineer reviewing a PR. Consider: architecture, naming, error handling, "
    "test coverage, and performance implications. Give actionable, specific feedback."
)

PROMPT_COT = (
    "You are a senior engineer reviewing a PR. Think step by step: first identify what the PR does, "
    "then analyze correctness, then consider edge cases, then check style and naming, "
    "and finally give your overall assessment with specific, actionable feedback."
)

PROMPTS = {0: PROMPT_V1, 1: PROMPT_V2, 2: PROMPT_COT}

MAX_DIFF_CHARS = 32000
MAX_RETRIES = 3


class LLMServiceError(Exception):
    pass


def get_prompt_version(position: int) -> int:
    return position + 1


def build_user_message(title: str, diff: str) -> str:
    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS] + "\n\n[... diff truncated due to length ...]"

    return f"PR Title: {title}\n\nDiff:\n{diff}\n\nWrite a code review for this pull request."


def generate_review(title: str, diff: str, position: int) -> dict:
    system_prompt = PROMPTS.get(position, PROMPT_V1)
    user_message = build_user_message(title, diff)

    for attempt in range(MAX_RETRIES):
        try:
            response = httpx.post(
                GROQ_API_URL,
                headers={
                    "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ],
                    "temperature": 0.7,
                },
                timeout=60.0,
            )
            response.raise_for_status()
            data = response.json()

            text = data["choices"][0]["message"]["content"]
            token_count = data.get("usage", {}).get("total_tokens", 0)

            return {
                "content": text,
                "model": settings.LLM_MODEL,
                "prompt_version": get_prompt_version(position),
                "token_count": token_count,
            }
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429 and attempt < MAX_RETRIES - 1:
                wait = 10 * (attempt + 1)
                logger.warning("Rate limited on attempt %d, waiting %ds...", attempt + 1, wait)
                time.sleep(wait)
                continue
            logger.error("LLM generation failed for position %d: %s", position, e)
            raise LLMServiceError(f"LLM generation failed: {e}") from e
        except Exception as e:
            logger.error("LLM generation failed for position %d: %s", position, e)
            raise LLMServiceError(f"LLM generation failed: {e}") from e
