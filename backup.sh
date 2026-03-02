#!/bin/bash
# 💾 Backup Script for Web Content Fetcher

set -e

# Configuration
BACKUP_DIR="/opt/backups"
APP_DIR="/opt/web-content-fetcher"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=7

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

# Create backup directory if not exists
mkdir -p "$BACKUP_DIR"

log_info "Starting backup..."

# Backup application code and config
log_info "Backing up application files..."
tar -czf "$BACKUP_DIR/app_$DATE.tar.gz" \
    -C "$APP_DIR" \
    --exclude='.git' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='venv' \
    .

# Backup Docker volumes if any
if docker volume ls -q | grep -q .; then
    log_info "Backing up Docker volumes..."
    docker run --rm \
        -v app_data:/data \
        -v "$BACKUP_DIR":/backup \
        alpine \
        tar czf "/backup/volume_$DATE.tar.gz" -C /data .
fi

# Backup environment file (exclude secrets if needed)
if [ -f "$APP_DIR/.env" ]; then
    log_info "Backing up environment file..."
    cp "$APP_DIR/.env" "$BACKUP_DIR/.env_$DATE"
fi

# List backups
log_info "Backup complete. Available backups:"
ls -lh "$BACKUP_DIR"/*.tar.gz 2>/dev/null || echo "No backups found"

# Cleanup old backups
log_info "Cleaning up backups older than $RETENTION_DAYS days..."
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +$RETENTION_DAYS -delete
find "$BACKUP_DIR" -name ".env_*" -mtime +$RETENTION_DAYS -delete 2>/dev/null || true

# Calculate total backup size
TOTAL_SIZE=$(du -sh "$BACKUP_DIR" 2>/dev/null || echo "0")
log_info "Total backup size: $TOTAL_SIZE"

log_info "✅ Backup completed successfully!"

# Optional: Upload to cloud storage
# Uncomment and configure below for cloud backup
#
# AWS S3
# aws s3 cp "$BACKUP_DIR/app_$DATE.tar.gz" s3://your-bucket/backups/ --storage-class STANDARD_IA
#
# Google Cloud Storage
# gsutil cp "$BACKUP_DIR/app_$DATE.tar.gz" gs://your-bucket/backups/
#
# Azure Blob Storage
# az storage blob upload --container-name backups --file "$BACKUP_DIR/app_$DATE.tar.gz" --name "app_$DATE.tar.gz"

exit 0
