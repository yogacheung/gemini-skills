#!/usr/bin/env bash
# Read-only GitHub CLI wrapper for collecting compact CI failure logs and PR review comments.

set -euo pipefail

RUN_ID=""
PR_NUM=""
REPO=""
TAIL_LINES=120
DRY_RUN=0

usage() {
  cat <<'EOF'
Usage: collect_ci_failure.sh [OPTIONS]

Read-only GitHub CLI helper to collect compact GitHub Actions failure logs
and/or pull request checks and review comments.

Options:
  --run <id>          GitHub Actions workflow run ID to inspect (--log-failed)
  --pr <number>       Pull request number to inspect checks and review comments
  --repo <owner/name> Optional repository override (default: current git repo)
  --tail <lines>      Max failed log lines to display (default: 120)
  --dry-run           Print the exact read-only gh commands without executing
  -h, --help          Show this help message and exit

Examples:
  collect_ci_failure.sh --run 123456789
  collect_ci_failure.sh --pr 42 --tail 80
  collect_ci_failure.sh --pr 42 --repo octocat/hello-world --dry-run
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --run)
      [[ $# -ge 2 ]] || { echo "Error: --run requires a value." >&2; exit 2; }
      RUN_ID="$2"
      shift 2
      ;;
    --pr)
      [[ $# -ge 2 ]] || { echo "Error: --pr requires a value." >&2; exit 2; }
      PR_NUM="$2"
      shift 2
      ;;
    --repo)
      [[ $# -ge 2 ]] || { echo "Error: --repo requires a value." >&2; exit 2; }
      REPO="$2"
      shift 2
      ;;
    --tail)
      [[ $# -ge 2 ]] || { echo "Error: --tail requires a value." >&2; exit 2; }
      TAIL_LINES="$2"
      shift 2
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$RUN_ID" && -z "$PR_NUM" ]]; then
  echo "Error: Provide at least one of --run <id> or --pr <number>." >&2
  usage >&2
  exit 2
fi

if [[ -n "$RUN_ID" && ! "$RUN_ID" =~ ^[0-9]+$ ]]; then
  echo "Error: --run must be a numeric workflow run ID." >&2
  exit 2
fi

if [[ -n "$PR_NUM" && ! "$PR_NUM" =~ ^[0-9]+$ ]]; then
  echo "Error: --pr must be a numeric pull request number." >&2
  exit 2
fi

if [[ ! "$TAIL_LINES" =~ ^[0-9]+$ || "$TAIL_LINES" -le 0 ]]; then
  echo "Error: --tail must be a positive integer." >&2
  exit 2
fi

if [[ -n "$REPO" && ! "$REPO" =~ ^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$ ]]; then
  echo "Error: --repo must match owner/repo format." >&2
  exit 2
fi

if [[ "$DRY_RUN" -eq 0 ]]; then
  if ! command -v gh >/dev/null 2>&1; then
    echo "Error: GitHub CLI ('gh') is not installed or not on PATH." >&2
    exit 1
  fi
fi

REPO_ARGS=()
API_REPO="{owner}/{repo}"
if [[ -n "$REPO" ]]; then
  REPO_ARGS=(-R "$REPO")
  API_REPO="$REPO"
fi

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run] '
    printf '%q ' "$@"
    printf '\n'
  else
    "$@"
  fi
}

if [[ -n "$RUN_ID" ]]; then
  echo "=== Workflow Run Summary (#${RUN_ID}) ==="
  run_cmd gh run view "$RUN_ID" "${REPO_ARGS[@]}"
  echo "=== Failed Step Logs (last ${TAIL_LINES} lines) ==="
  if [[ "$DRY_RUN" -eq 1 ]]; then
    printf '[dry-run] '
    printf '%q ' gh run view "$RUN_ID" "${REPO_ARGS[@]}" --log-failed
    printf '| tail -n %q\n' "$TAIL_LINES"
  else
    gh run view "$RUN_ID" "${REPO_ARGS[@]}" --log-failed | tail -n "$TAIL_LINES"
  fi
fi

if [[ -n "$PR_NUM" ]]; then
  echo "=== PR Checks (#${PR_NUM}) ==="
  run_cmd gh pr checks "$PR_NUM" "${REPO_ARGS[@]}"
  echo "=== PR Review Comments (#${PR_NUM}) ==="
  run_cmd gh api "repos/${API_REPO}/pulls/${PR_NUM}/comments" \
    --jq '.[] | {id, path, line, author: .user.login, body}'
fi
