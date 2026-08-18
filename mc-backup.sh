#!/usr/bin/env bash
set -euo pipefail

# Configuration — edit as needed
SERVER_DIR="/srv/minecraft/myserver"
BACKUP_DIR="/var/backups/minecraft/myserver"
KEEP=14  # keep this many backups

TIMESTAMP=$(date +%Y%m%d-%H%M%S)
mkdir -p "$BACKUP_DIR"

echo "[mc-backup] Starting backup $TIMESTAMP"

# If running under systemd service name minecraft-myserver, stop it for a consistent filesystem state
STOPPED_BY_SYSTEMD=false
if command -v systemctl >/dev/null 2>&1 && systemctl is-active --quiet minecraft-myserver; then
  echo "[mc-backup] Stopping minecraft-myserver for consistent backup..."
  systemctl stop minecraft-myserver
  STOPPED_BY_SYSTEMD=true
fi

cd "$SERVER_DIR"

# Files and folders to include — adjust if your setup uses different names
INCLUDE=(world world_nether world_the_end plugins mods server.properties eula.txt ops.json whitelist.json config)

# Build tar include args (only existing paths)
TAR_ARGS=()
for p in "${INCLUDE[@]}"; do
  if [ -e "$p" ]; then
    TAR_ARGS+=("$p")
  fi
done

if [ ${#TAR_ARGS[@]} -eq 0 ]; then
  echo "[mc-backup] No known server files found in $SERVER_DIR — aborting"
  if [ "$STOPPED_BY_SYSTEMD" = true ]; then systemctl start minecraft-myserver; fi
  exit 1
fi

OUT="$BACKUP_DIR/mc-backup-$TIMESTAMP.tar.gz"
# Exclude heavy/volatile folders if present
tar --exclude='logs' --exclude='cache' -czf "$OUT" "${TAR_ARGS[@]}"

# Restart server if it was stopped
if [ "$STOPPED_BY_SYSTEMD" = true ]; then
  echo "[mc-backup] Starting minecraft-myserver"
  systemctl start minecraft-myserver
fi

# Rotate old backups
ls -1t "$BACKUP_DIR"/mc-backup-*.tar.gz 2>/dev/null | tail -n +$((KEEP+1)) | xargs -r rm --

echo "[mc-backup] Backup complete: $OUT"

# Optional: upload with rclone
# rclone copy "$OUT" remote:backups/minecraft || echo "[mc-backup] rclone upload failed (if configured)"

exit 0
