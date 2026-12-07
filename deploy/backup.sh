#!/bin/sh
# Daily backup of the database and uploads from the Docker volume (run from cron on the VPS).
set -e
STAMP=$(date +%Y%m%d-%H%M)
mkdir -p "$HOME/swansetu-backups"
docker compose -f "$(dirname "$0")/docker-compose.yml" exec -T app python -c "
import sqlite3; s = sqlite3.connect('/data/ggn.db'); d = sqlite3.connect('/data/backup.db'); s.backup(d); d.close()"
docker run --rm -v deploy_swansetu-data:/data -v "$HOME/swansetu-backups":/out alpine \
  tar czf "/out/swansetu-$STAMP.tgz" -C /data backup.db uploads
find "$HOME/swansetu-backups" -name 'swansetu-*.tgz' -mtime +14 -delete
