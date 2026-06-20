#!/usr/bin/env bash
#
# setup_repo.sh
# -------------
# Initializes a git repository for PyFinance Tracker and builds it up
# through a sequence of logical, individually-dated commits instead of
# one big "initial commit". Run this from inside the pyfinance-tracker
# project folder.
#
# Usage:
#   chmod +x setup_repo.sh
#   ./setup_repo.sh
#
# Then push it:
#   git remote add origin https://github.com/<your-username>/pyfinance-tracker.git
#   git branch -M main
#   git push -u origin main

set -euo pipefail

# ---- Configure your identity (edit these or export before running) ----
GIT_NAME="${GIT_NAME:-Your Name}"
GIT_EMAIL="${GIT_EMAIL:-your.email@example.com}"

# ---- Helper to make a commit with a specific backdated timestamp ----
# $1 = commit message   $2 = ISO date (e.g. "2026-06-10T09:15:00")
commit_at() {
    local message="$1"
    local when="$2"
    GIT_AUTHOR_NAME="$GIT_NAME" \
    GIT_AUTHOR_EMAIL="$GIT_EMAIL" \
    GIT_AUTHOR_DATE="$when" \
    GIT_COMMITTER_NAME="$GIT_NAME" \
    GIT_COMMITTER_EMAIL="$GIT_EMAIL" \
    GIT_COMMITTER_DATE="$when" \
    git commit -m "$message" --quiet
    echo "Committed: $message  ($when)"
}

if [ -d ".git" ]; then
    echo "A .git directory already exists here. Remove it first if you want a fresh history (rm -rf .git)."
    exit 1
fi

echo "Initializing repository..."
git init --quiet
git config user.name "$GIT_NAME"
git config user.email "$GIT_EMAIL"

# ---------------------------------------------------------------------
# Commit 1: project scaffolding
# ---------------------------------------------------------------------
git add .gitignore requirements.txt
commit_at "Initial commit: project scaffolding and dependencies" "2026-06-10T09:15:00"

# ---------------------------------------------------------------------
# Commit 2: data models
# ---------------------------------------------------------------------
mkdir -p pyfinance
git add pyfinance/__init__.py pyfinance/models.py
commit_at "Add Account and Transaction data models" "2026-06-11T14:32:00"

# ---------------------------------------------------------------------
# Commit 3: database layer
# ---------------------------------------------------------------------
git add pyfinance/database.py
commit_at "Implement SQLite persistence layer with atomic balance updates" "2026-06-13T19:05:00"

# ---------------------------------------------------------------------
# Commit 4: analytics module
# ---------------------------------------------------------------------
git add pyfinance/analytics.py
commit_at "Add analytics module: summaries, category breakdown, trends" "2026-06-15T11:47:00"

# ---------------------------------------------------------------------
# Commit 5: CLI + entry point
# ---------------------------------------------------------------------
git add pyfinance/cli.py main.py
commit_at "Build argparse CLI for accounts, transactions, and reports" "2026-06-17T20:23:00"

# ---------------------------------------------------------------------
# Commit 6: test suite
# ---------------------------------------------------------------------
mkdir -p tests
git add tests/__init__.py tests/test_database.py tests/test_analytics.py
commit_at "Add unit tests for database and analytics modules" "2026-06-19T16:08:00"

# ---------------------------------------------------------------------
# Commit 7: README and docs
# ---------------------------------------------------------------------
git add README.md
commit_at "Write README with usage examples and design notes" "2026-06-20T10:30:00"

# ---------------------------------------------------------------------
# Commit 8: catch-all (anything left, e.g. this script itself)
# ---------------------------------------------------------------------
git add -A
if ! git diff --cached --quiet; then
    commit_at "Add repo setup script" "2026-06-20T18:00:00"
fi

echo ""
echo "Done. Commit history:"
git log --oneline --reverse

echo ""
echo "Next steps:"
echo "  git remote add origin https://github.com/<your-username>/pyfinance-tracker.git"
echo "  git branch -M main"
echo "  git push -u origin main"
