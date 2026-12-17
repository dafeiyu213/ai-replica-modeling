#!/usr/bin/env bash
# Install / update the AI 复刻建模 skill into an Agent Skills directory.
#
# Usage:
#   bash install.sh                 # -> ~/.workbuddy/skills/reference-image-reconstruction
#   bash install.sh --claude        # -> ~/.claude/skills/reference-image-reconstruction
#   bash install.sh --dir /path     # -> /path/reference-image-reconstruction
#   bash install.sh --update        # only pull if already installed
#
# Safe by design: never deletes anything; re-running updates in place.

set -euo pipefail

REPO_URL="https://github.com/dafeiyu213/ai-replica-modeling.git"
SKILL_NAME="reference-image-reconstruction"
BASE="${HOME}/.workbuddy/skills"
UPDATE_ONLY=0

while [ $# -gt 0 ]; do
  case "$1" in
    --claude) BASE="${HOME}/.claude/skills"; shift ;;
    --dir)    BASE="${2:?--dir needs a path}"; shift 2 ;;
    --update) UPDATE_ONLY=1; shift ;;
    -h|--help)
      sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

TARGET="${BASE}/${SKILL_NAME}"

clone() {
  mkdir -p "$BASE"
  # github over TLS is flaky on some networks: prefer openssl, fall back to default, retry.
  local attempt
  for attempt in 1 2 3; do
    if git -c http.sslBackend=openssl -c http.version=HTTP/1.1 clone --depth 1 "$REPO_URL" "$TARGET" 2>/dev/null; then
      return 0
    fi
    if git clone --depth 1 "$REPO_URL" "$TARGET" 2>/dev/null; then
      return 0
    fi
    echo "clone attempt ${attempt} failed, retrying..." >&2
    # Never delete $TARGET here: git cleans up its own partial clone, and the
    # target may have been an empty directory supplied by the user.
    sleep 2
  done
  echo "clone failed after 3 attempts" >&2
  return 1
}

if [ -d "$TARGET/.git" ]; then
  echo "updating existing install: $TARGET"
  if ! git -C "$TARGET" -c http.sslBackend=openssl -c http.version=HTTP/1.1 pull --ff-only; then
    echo "pull failed, keeping current copy (nothing deleted)" >&2
    exit 1
  fi
elif [ -d "$TARGET" ] && [ -n "$(ls -A "$TARGET" 2>/dev/null || true)" ]; then
  echo "refuse: $TARGET exists and is not a git checkout" >&2
  echo "move it away first, or use --dir to install elsewhere" >&2
  exit 1
elif [ "$UPDATE_ONLY" = "1" ]; then
  echo "not installed at $TARGET, nothing to update" >&2
  exit 1
else
  echo "cloning into $TARGET"
  clone
fi

if [ ! -f "$TARGET/SKILL.md" ]; then
  echo "install incomplete: SKILL.md missing" >&2
  exit 1
fi

if command -v python3 >/dev/null 2>&1; then
  python3 "$TARGET/scripts/validate_skill.py" "$TARGET"
elif command -v python >/dev/null 2>&1; then
  python "$TARGET/scripts/validate_skill.py" "$TARGET"
else
  echo "python not found, skipped validation" >&2
fi

cat <<EOF

installed: $TARGET

next:
  1. restart the session (skills load at startup)
  2. ask something like: 按参考图还原这个建筑

workspace bootstrap:
  python3 "$TARGET/scripts/init_project.py" ./my-project --name demo --kind building --unit m
EOF
