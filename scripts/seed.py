import sys
import requests

BASE_URL = "http://localhost:8000/api/v1"

SEED_PRS = [
    {"repo": "facebook/react", "pr_numbers": [1, 2, 3]},
    {"repo": "pallets/flask", "pr_numbers": [1, 5, 10]},
    {"repo": "fastapi/fastapi", "pr_numbers": [1, 2]},
    {"repo": "django/django", "pr_numbers": [1, 2]},
]


def main():
    print("Registering seed user...")
    resp = requests.post(f"{BASE_URL}/auth/register", json={
        "username": "admin",
        "password": "admin123",
    })
    if resp.status_code == 201:
        print(f"Created user: {resp.json()['username']}")
    elif resp.status_code == 400:
        print("User already exists, continuing with login")
    else:
        print(f"Registration failed: {resp.status_code} {resp.text}")
        sys.exit(1)

    print("Logging in...")
    resp = requests.post(f"{BASE_URL}/auth/token", data={
        "username": "admin",
        "password": "admin123",
    })
    if resp.status_code != 200:
        print(f"Login failed: {resp.status_code} {resp.text}")
        sys.exit(1)

    token = resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("Authenticated successfully")

    total_imported = 0
    for entry in SEED_PRS:
        repo = entry["repo"]
        pr_numbers = entry["pr_numbers"]
        print(f"\nImporting {len(pr_numbers)} PRs from {repo}...")

        resp = requests.post(
            f"{BASE_URL}/prs/import",
            json={"repo": repo, "pr_numbers": pr_numbers},
            headers=headers,
        )

        if resp.status_code == 200:
            data = resp.json()
            count = len(data.get("pr_ids", []))
            total_imported += count
            print(f"  Queued {count} PRs (task: {data.get('task_id', 'n/a')})")
        else:
            print(f"  Failed: {resp.status_code} {resp.text}")

    print(f"\nDone. Imported {total_imported} PRs total.")
    print("Reviews will be generated in the background by the Celery worker.")


if __name__ == "__main__":
    main()
