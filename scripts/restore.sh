#!/bin/bash

# ============================================
# Email RAG Bot - Restore Script
# ============================================
# This script restores backups of:
# - PostgreSQL database
# - Redis data
# - ChromaDB collections
# - Application data (uploads, reports)
# ============================================

set -e  # Exit on error

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/backups}"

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

# Display usage
usage() {
    cat << EOF
Usage: $0 [OPTIONS]

Restore Email RAG Bot backups

OPTIONS:
    -b, --backup-id BACKUP_ID    Backup ID to restore (e.g., 20231229_120000)
    -t, --type TYPE              Type of backup to restore:
                                  all (default)
                                  postgres
                                  redis
                                  chromadb
                                  app_data
    -h, --help                   Display this help message

EXAMPLES:
    # Restore all backups from a specific date
    $0 --backup-id 20231229_120000

    # Restore only PostgreSQL
    $0 --backup-id 20231229_120000 --type postgres

    # Restore all backups from latest
    $0 --type all

EOF
    exit 1
}

# Parse arguments
BACKUP_ID=""
BACKUP_TYPE="all"

while [[ $# -gt 0 ]]; do
    case $1 in
        -b|--backup-id)
            BACKUP_ID="$2"
            shift 2
            ;;
        -t|--type)
            BACKUP_TYPE="$2"
            shift 2
            ;;
        -h|--help)
            usage
            ;;
        *)
            error "Unknown option: $1"
            usage
            ;;
    esac
done

# If no backup ID provided, find the latest
if [ -z "$BACKUP_ID" ]; then
    log "No backup ID provided, finding latest backup..."
    BACKUP_ID=$(ls -t "${BACKUP_DIR}/postgres"/*.gz 2>/dev/null | head -1 | xargs -I {} basename {} | sed 's/postgres_//' | sed 's/.dump.gz//')
    
    if [ -z "$BACKUP_ID" ]; then
        error "No backups found in ${BACKUP_DIR}"
        exit 1
    fi
    
    log "Using latest backup: ${BACKUP_ID}"
fi

# Confirm restore
warning "This will restore data from backup ID: ${BACKUP_ID}"
warning "This operation cannot be undone!"
read -p "Are you sure you want to continue? (yes/no): " confirm

if [ "$confirm" != "yes" ]; then
    log "Restore cancelled"
    exit 0
fi

# ============================================
# PostgreSQL Restore
# ============================================
restore_postgres() {
    log "Restoring PostgreSQL database..."
    
    local POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
    local POSTGRES_PORT="${POSTGRES_PORT:-5432}"
    local POSTGRES_USER="${POSTGRES_USER:-postgres}"
    local POSTGRES_DB="${POSTGRES_DB:-email_rag_bot}"
    local POSTGRES_PASSWORD="${POSTGRES_PASSWORD}"
    
    local BACKUP_FILE="${BACKUP_DIR}/postgres/postgres_${BACKUP_ID}.dump.gz"
    
    if [ ! -f "$BACKUP_FILE" ]; then
        error "PostgreSQL backup not found: ${BACKUP_FILE}"
        return 1
    fi
    
    export PGPASSWORD="$POSTGRES_PASSWORD"
    
    # Drop existing database (optional - use with caution)
    # psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -c "DROP DATABASE IF EXISTS ${POSTGRES_DB};"
    # psql -h "$POSTGRES_HOST" -p "$POSTGRES_PORT" -U "$POSTGRES_USER" -c "CREATE DATABASE ${POSTGRES_DB};"
    
    # Restore from backup
    gunzip -c "$BACKUP_FILE" | pg_restore \
        -h "$POSTGRES_HOST" \
        -p "$POSTGRES_PORT" \
        -U "$POSTGRES_USER" \
        -d "$POSTGRES_DB" \
        -c \
        --if-exists \
        2>&1 || {
        error "PostgreSQL restore failed"
        return 1
    }
    
    log "PostgreSQL restore completed"
    unset PGPASSWORD
}

# ============================================
# Redis Restore
# ============================================
restore_redis() {
    log "Restoring Redis data..."
    
    local REDIS_HOST="${REDIS_HOST:-localhost}"
    local REDIS_PORT="${REDIS_PORT:-6379}"
    local REDIS_PASSWORD="${REDIS_PASSWORD}"
    local REDIS_DATA_DIR="/var/lib/redis"
    
    local BACKUP_FILE="${BACKUP_DIR}/redis/redis_${BACKUP_ID}.rdb.gz"
    
    if [ ! -f "$BACKUP_FILE" ]; then
        error "Redis backup not found: ${BACKUP_FILE}"
        return 1
    fi
    
    # Stop Redis
    log "Stopping Redis..."
    if command -v systemctl &> /dev/null; then
        systemctl stop redis
    elif command -v service &> /dev/null; then
        service redis stop
    else
        warning "Could not stop Redis automatically. Please stop Redis manually."
        read -p "Press Enter when Redis is stopped..."
    fi
    
    # Backup current RDB file
    if [ -f "${REDIS_DATA_DIR}/dump.rdb" ]; then
        cp "${REDIS_DATA_DIR}/dump.rdb" "${REDIS_DATA_DIR}/dump.rdb.before_restore"
        log "Current RDB backed up to dump.rdb.before_restore"
    fi
    
    # Restore backup
    gunzip -c "$BACKUP_FILE" > "${REDIS_DATA_DIR}/dump.rdb"
    
    # Set correct permissions
    chown redis:redis "${REDIS_DATA_DIR}/dump.rdb"
    chmod 640 "${REDIS_DATA_DIR}/dump.rdb"
    
    # Start Redis
    log "Starting Redis..."
    if command -v systemctl &> /dev/null; then
        systemctl start redis
    elif command -v service &> /dev/null; then
        service redis start
    else
        warning "Could not start Redis automatically. Please start Redis manually."
    fi
    
    log "Redis restore completed"
}

# ============================================
# ChromaDB Restore
# ============================================
restore_chromadb() {
    log "Restoring ChromaDB data..."
    
    local CHROMADB_PATH="${CHROMADB_PATH:-/app/data/chromadb}"
    local BACKUP_FILE="${BACKUP_DIR}/chromadb/chromadb_${BACKUP_ID}.tar.gz"
    
    if [ ! -f "$BACKUP_FILE" ]; then
        error "ChromaDB backup not found: ${BACKUP_FILE}"
        return 1
    fi
    
    # Backup current data
    if [ -d "$CHROMADB_PATH" ]; then
        mv "$CHROMADB_PATH" "${CHROMADB_PATH}.before_restore"
        log "Current ChromaDB backed up to ${CHROMADB_PATH}.before_restore"
    fi
    
    # Create directory
    mkdir -p "$CHROMADB_PATH"
    
    # Restore backup
    tar -xzf "$BACKUP_FILE" -C "$CHROMADB_PATH"
    
    log "ChromaDB restore completed"
}

# ============================================
# Application Data Restore
# ============================================
restore_app_data() {
    log "Restoring application data..."
    
    local UPLOAD_DIR="${UPLOAD_DIR:-/app/uploads}"
    local REPORTS_DIR="${REPORTS_DIR:-/app/reports}"
    
    # Restore uploads
    local UPLOADS_BACKUP="${BACKUP_DIR}/app_data/uploads_${BACKUP_ID}.tar.gz"
    if [ -f "$UPLOADS_BACKUP" ]; then
        if [ -d "$UPLOAD_DIR" ]; then
            mv "$UPLOAD_DIR" "${UPLOAD_DIR}.before_restore"
        fi
        mkdir -p "$UPLOAD_DIR"
        tar -xzf "$UPLOADS_BACKUP" -C "$UPLOAD_DIR"
        log "Uploads restore completed"
    else
        warning "Uploads backup not found: ${UPLOADS_BACKUP}"
    fi
    
    # Restore reports
    local REPORTS_BACKUP="${BACKUP_DIR}/app_data/reports_${BACKUP_ID}.tar.gz"
    if [ -f "$REPORTS_BACKUP" ]; then
        if [ -d "$REPORTS_DIR" ]; then
            mv "$REPORTS_DIR" "${REPORTS_DIR}.before_restore"
        fi
        mkdir -p "$REPORTS_DIR"
        tar -xzf "$REPORTS_BACKUP" -C "$REPORTS_DIR"
        log "Reports restore completed"
    else
        warning "Reports backup not found: ${REPORTS_BACKUP}"
    fi
}

# ============================================
# Main Execution
# ============================================
main() {
    log "Starting restore process for backup ID: ${BACKUP_ID}"
    
    case "$BACKUP_TYPE" in
        all)
            restore_postgres
            restore_redis
            restore_chromadb
            restore_app_data
            ;;
        postgres)
            restore_postgres
            ;;
        redis)
            restore_redis
            ;;
        chromadb)
            restore_chromadb
            ;;
        app_data)
            restore_app_data
            ;;
        *)
            error "Invalid backup type: ${BACKUP_TYPE}"
            usage
            ;;
    esac
    
    log "Restore process completed successfully!"
    log "Please verify that all services are running correctly."
}

# Run main function
main "$@"

exit 0
