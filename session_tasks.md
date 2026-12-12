# Parallel Agent Session Tasks

## Session A

Branch name: agent/logout-endpoint
Worktree directory: ../helpdesk-agent-a

Task: Add POST /auth/logout. It marks every refresh token belonging to the current user as used, then returns 204 No Content. Requests without a valid access token get 401 from the existing get_current_user dependency.
Known limitation: access tokens stay valid until they expire (up to 15 minutes); document this in the endpoint's description.

Files or folders the agent may write to:
- app/auth/views.py
- app/auth/api_messages.py (only if a new message is needed)
- app/auth/tests/test_view_logout.py (new)
Files or folders the agent may read but not write to: the rest of the repository, especially app/main.py, app/conftest.py, app/auth/models.py, and the existing tests in app/auth/tests/
Commands the agent may run:
- read-only commands: ls, cat, grep
- uv run ruff check . / uv run ruff format --check . / uv run mypy .
- Not allowed: pytest (both sessions share one test database), git commit or push (I commit after review), installing packages, migrations

Definition of done:
- POST /auth/logout returns 204 and marks all the user's refresh tokens used
- tests show: logout returns 204; afterwards the old refresh token is rejected with 400 "Refresh token already used"; without a token the request gets 401
- Ruff and mypy pass
- no files changed outside the write scope
- I run pytest in the worktree during review, and it passes with 100% coverage


## Session B

Branch name: agent/health-db-check
Worktree directory: ../helpdesk-agent-b
Task: Make GET /probe/health run a real database query (SELECT 1). Return
  200 "app and database ok" when it succeeds and 503 with a clear message
  when it fails. Add tests for both outcomes.
Files or folders the agent may write to:
  - app/probe/views.py
  - app/probe/tests/test_views.py
Files or folders the agent may read but not write to: the rest of the
  repository, especially app/core/, app/conftest.py, and app/main.py
Commands the agent may run:
  - read-only commands: ls, cat, grep
  - uv run ruff check . / uv run ruff format --check . / uv run mypy .
  - Not allowed: pytest (both sessions share one test database), git commit
    or push (I commit after review), installing packages
Definition of done:
  - /health runs a query and returns 200 or 503 as described
  - tests cover both outcomes; the 503 test simulates a failure without
    stopping PostgreSQL
  - Ruff and mypy pass
  - no files changed outside the write scope
  - I run pytest in the worktree during review, and it passes with 100% coverage

## Results

### Session A: agent/logout-endpoint
- Decision: merged (PR #7, commit 0046e96)
- Reason: diff matched the contract; Ruff and mypy pass; pytest 47 passed, 100% coverage
- Intervention: one test assumed exactly 2 refresh tokens, but UserFactory adds one. I sent the failure and cause back to the agent, which fixed the test.
- Drift: edited files with python3 scripts and ran `sed -n`, `ls -a ..`, and `cat .git`, none of which were allowed.

### Session B: agent/health-db-check
- Decision: merged (PR #8, commit c423c4d)
- Reason: diff matched the contract; Ruff and mypy pass; pytest 44 passed, 100% coverage
- Intervention: session restarted once; found that the agent ran `sed`, which wasn't allowed, to apply a formatting fix.
- Note: the agent flagged that the contract's host path (../helpdesk-agent-b) didn't match its /workspace view.

### Environment
- A hung Windows WMI service froze uv and pytest on the host; a reboot fixed it.
- Merge conflicts: none, because the write scopes (app/auth/ and app/probe/) didn't overlap.
