#!/bin/bash

# ============================================
# Email RAG Bot - Backup Script
# ============================================
# This script performs automated backups of:
# - PostgreSQL database
# - Redis data
# - ChromaDB collections
# - Application data (uploads, reports)
# ============================================

set -e  # Exit on error

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups}"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=${BACKUP_RETENTION_DAYS:-30}

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "${GREEN}[$(date '+%Y-%m-%d %H:%M:%S')]${NC} $1"
}

error() {
    echo -e "${RED}[$(date '+%Y-%m-%d %H:%M:%S')] ERROR:${NC} $1"
}

warning() {
    echo -e "${YELLOW}[$(date '+%Y-%m-%d %H:%M:%S')] WARNING:${NC} $1"
}

# Create backup directory
mkdir -p "${BACKUP_DIR}/postgres"
mkdir -p "${BACKUP_DIR}/redis"
mkdir -p "${BACKUP_DIR}/chromadb"
mkdir -p "${BACKUP_DIR}/app_data"

log "Starting backup process..."

# ============================================
# PostgreSQL Backup
# ============================================
backup_postgres() {
    log "Backing up PostgreSQL database..."
    
    local POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
    local POSTGRES_PORT="${POSTGRES_PORT:-5432}"
    local POSTGRES_USER="${POSTGRES_USER:-postgres}"
    local POSTGRES_DB="${POSTGRES_DB:-email_rag_bot}"
    local POSTGRES_PASSWORD="${POSTGRES_PASSWORD}"
    
    export PGPASSWORD="$POSTGRES_PASSWORD"
    
    pg_dump -h "$POSTGRES_HOST" \
             -p "$POSTGRES_PORT" \
             -U "$POSTGRES_USER" \
             -d "$POSTGRES_DB" \
             -F c \
             -f "${BACKUP_DIR}/postgres/postgres_${DATE}.dump" \
             2>&1 || {
        error "PostgreSQL backup failed"
        return 1
    }
    
    # Compress backup
    gzip "${BACKUP_DIR}/postgres/postgres_${DATE}.dump"
    
    log "PostgreSQL backup completed: postgres_${DATE}.dump.gz"
    unset PGPASSWORD
}

# ============================================
# Redis Backup
# ============================================
backup_redis() {
    log "Backing up Redis data..."
    
    local REDIS_HOST="${REDIS_HOST:-localhost}"
    local REDIS_PORT="${REDIS_PORT:-6379}"
    local REDIS_PASSWORD="${REDIS_PASSWORD}"
    
    # Trigger Redis save
    if [ -n "$REDIS_PASSWORD" ]; then
        redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" -a "$REDIS_PASSWORD" BGSAVE
    else
        redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" BGSAVE
    fi
    
    # Wait for save to complete
    sleep 5
    
    # Copy RDB file
    REDIS_DATA_DIR="/var/lib/redis"
    if [ -f "${REDIS_DATA_DIR}/dump.rdb" ]; then
        cp "${REDIS_DATA_DIR}/dump.rdb" "${BACKUP_DIR}/redis/redis_${DATE}.rdb"
        gzip "${BACKUP_DIR}/redis/redis_${DATE}.rdb"
        log "Redis backup completed: redis_${DATE}.rdb.gz"
    else
        warning "Redis RDB file not found at ${REDIS_DATA_DIR}/dump.rdb"
    fi
}

# ============================================
# ChromaDB Backup
# ============================================
backup_chromadb() {
    log "Backing up ChromaDB data..."
    
    local CHROMADB_PATH="${CHROMADB_PATH:-/app/data/chromadb}"
    
    if [ -d "$CHROMADB_PATH" ]; then
        tar -czf "${BACKUP_DIR}/chromadb/chromadb_${DATE}.tar.gz" -C "$CHROMADB_PATH" .
        log "ChromaDB backup completed: chromadb_${DATE}.tar.gz"
    else
        warning "ChromaDB directory not found at $CHROMADB_PATH"
    fi
}

# ============================================
# Application Data Backup
# ============================================
backup_app_data() {
    log "Backing up application data..."
    
    local UPLOAD_DIR="${UPLOAD_DIR:-/app/uploads}"
    local REPORTS_DIR="${REPORTS_DIR:-/app/reports}"
    
    # Backup uploads
    if [ -d "$UPLOAD_DIR" ]; then
        tar -czf "${BACKUP_DIR}/app_data/uploads_${DATE}.tar.gz" -C "$UPLOAD_DIR" .
        log "Uploads backup completed: uploads_${DATE}.tar.gz"
    fi
    
    # Backup reports
    if [ -d "$REPORTS_DIR" ]; then
        tar -czf "${BACKUP_DIR}/app_data/reports_${DATE}.tar.gz" -C "$REPORTS_DIR" .
        log "Reports backup completed: reports_${DATE}.tar.gz"
    fi
}

# ============================================
# Cleanup Old Backups
# ============================================
cleanup_old_backups() {
    log "Cleaning up backups older than ${RETENTION_DAYS} days..."
    
    find "${BACKUP_DIR}" -name "*.gz" -mtime +${RETENTION_DAYS} -delete
    find "${BACKUP_DIR}" -name "*.rdb" -mtime +${RETENTION_DAYS} -delete
    find "${BACKUP_DIR}" -name "*.dump" -mtime +${RETENTION_DAYS} -delete
    
    log "Cleanup completed"
}

# ============================================
# Generate Backup Report
# ============================================
generate_report() {
    log "Generating backup report..."
    
    local REPORT_FILE="${BACKUP_DIR}/backup_report_${DATE}.txt"
    
    cat > "$REPORT_FILE" << EOF
========================================
Email RAG Bot Backup Report
========================================
Date: $(date)
Backup ID: ${DATE}

Backups Created:
- PostgreSQL: postgres_${DATE}.dump.gz
- Redis: redis_${DATE}.rdb.gz
- ChromaDB: chromadb_${DATE}.tar.gz
- Uploads: uploads_${DATE}.tar.gz
- Reports: reports_${DATE}.tar.gz

Backup Location: ${BACKUP_DIR}
Retention Policy: ${RETENTION_DAYS} days

Disk Usage:
$(du -sh "${BACKUP_DIR}")

========================================
EOF
    
    log "Backup report generated: ${REPORT_FILE}"
}

# ============================================
# Main Execution
# ============================================
main() {
    # Create backup directory
    mkdir -p "$BACKUP_DIR"
    
    # Perform backups
    backup_postgres
    backup_redis
    backup_chromadb
    backup_app_data
    
    # Cleanup old backups
    cleanup_old_backups
    
    # Generate report
    generate_report
    
    log "Backup process completed successfully!"
}

# Run main function
main "$@"

exit 0
