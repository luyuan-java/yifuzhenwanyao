#!/usr/bin/env bash
set -euo pipefail
DATA_FILE="${1:-.local-data/yifu_platform_state.json}"
BACKUP_DIR="${2:-.local-data/backups}"
RETAIN="${3:-30}"

[ -f "$DATA_FILE" ] || { echo "Source state file not found: $DATA_FILE" >&2; exit 1; }
mkdir -p "$BACKUP_DIR"

HASH="$(sha256sum "$DATA_FILE" | awk '{print $1}')"
if [ -f "$BACKUP_DIR/LATEST.sha256" ] && [ "$(cat "$BACKUP_DIR/LATEST.sha256")" = "$HASH" ]; then
  echo "SKIP: state unchanged (sha256=$HASH)"
  exit 0
fi

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET="$BACKUP_DIR/yifu_state_${STAMP}.json"
cp -f "$DATA_FILE" "$TARGET"
echo "$HASH  $(basename "$TARGET")" > "${TARGET}.sha256"
echo "$HASH" > "$BACKUP_DIR/LATEST.sha256"

ls -1t "$BACKUP_DIR"/yifu_state_*.json 2>/dev/null | tail -n +$((RETAIN + 1)) | while read -r old; do
  rm -f "$old" "${old}.sha256"
done
echo "BACKUP OK: $TARGET (sha256=$HASH)"
