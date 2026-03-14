# CodeEval

CodeEval is a tool for building code-review evaluation datasets. It imports real pull requests from GitHub, generates multiple LLM-powered code reviews using different prompt strategies, and provides a human annotation interface for pairwise comparison. The annotated preferences are exported as fine-tuning datasets in JSONL, OpenAI, and Anthropic RLHF formats.

## Architecture

```
+------------------+     +-----------+     +-------------+
|                  |     |           |     |             |
|  React Frontend  +---->+  FastAPI  +---->+  PostgreSQL |
|  (Vite + TW)     |     |  Backend  |     |             |
|                  |     |           |     +-------------+
+------------------+     +-----+-----+
                               |
                         +-----+-----+     +-------------+
                         |           |     |             |
                         |  Celery   +---->+    Redis    |
                         |  Worker   |     |             |
                         |           |     +-------------+
                         +-----+-----+
                               |
                    +----------+----------+
                    |                     |
              +-----+-----+       +------+------+
              |  GitHub   |       |   Gemini    |
              |  API      |       |   API       |
              +-----------+       +-------------+
```

## Quickstart

```bash
cp .env.example .env        # add GITHUB_TOKEN and GEMINI_API_KEY
make dev                     # docker compose up --build
make seed                    # import sample PRs
```

Open http://localhost:3000 to annotate.

## Screenshot

![CodeEval Annotation UI](screenshot.png)

## Sample Export (JSONL)

```jsonl
{"id":"a1b2c3","repo":"facebook/react","pr_number":42,"diff":"diff --git ...","candidates":[{"position":0,"model":"gemini-2.0-flash","content":"The component re-renders unnecessarily..."},{"position":1,"model":"gemini-2.0-flash","content":"Consider memoizing the callback..."}],"annotations":[{"annotator":"alice","preferred_position":1,"both_bad":false}],"majority_preferred_position":1,"agreement_rate":1.0}
```

## Tech Stack

- **Backend**: Python 3.12, FastAPI, SQLAlchemy (async), Celery
- **Frontend**: React 19, Vite, Tailwind CSS, diff2html
- **Database**: PostgreSQL 16, Redis 7
- **LLM**: Google Gemini (via google-generativeai)
- **GitHub**: PyGithub
- **Auth**: JWT (python-jose), bcrypt (passlib)
- **Tooling**: uv, Docker Compose, Alembic, pytest, ruff
