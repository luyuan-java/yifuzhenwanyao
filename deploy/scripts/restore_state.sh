#!/usr/bin/env bash
set -euo pipefail
BACKUP_FILE="${1:?Usage: restore_state.sh <backup.json> [target_data_file]}"
TARGET_FILE="${2:-.local-data/yifu_platform_state.json}"

[ -f "$BACKUP_FILE" ] || { echo "Backup file not found: $BACKUP_FILE" >&2; exit 1; }
if [ -f "${BACKUP_FILE}.sha256" ]; then
  EXPECTED="$(awk '{print $1}' "${BACKUP_FILE}.sha256")"
  ACTUAL="$(sha256sum "$BACKUP_FILE" | awk '{print $1}')"
  [ "$EXPECTED" = "$ACTUAL" ] || { echo "SHA256 mismatch! expected=$EXPECTED actual=$ACTUAL" >&2; exit 1; }
fi
python3 -c 'import json,sys; json.load(open(sys.argv[1],"r",encoding="utf-8"))' "$BACKUP_FILE"
mkdir -p "$(dirname "$TARGET_FILE")"
[ -f "$TARGET_FILE" ] && cp -f "$TARGET_FILE" "${TARGET_FILE}.pre_restore_$(date -u +%Y%m%d%H%M%S).bak"
TMP="${TARGET_FILE}.restore.tmp"
cp -f "$BACKUP_FILE" "$TMP"
mv -f "$TMP" "$TARGET_FILE"
echo "RESTORE OK: $BACKUP_FILE -> $TARGET_FILE"
