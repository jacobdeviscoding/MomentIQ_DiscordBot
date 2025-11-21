#!/bin/bash

# Fixed PostgreSQL Backup Script for Ubuntu Systems
# This version works without the postgres user

# Configuration - CONFIGURED FOR YOUR SYSTEM
DB_NAME="dicord_bot"             # Your actual database name
DB_USER="postgres"               # Your database user
DB_HOST="localhost"              # Try localhost first (Docker port mapping)
DB_PORT="5432"                   # Database port
export PGPASSWORD="n3XdkNDUg2T&K*4h@a!"  # Database password (from .env)

# Alternative hosts to try if localhost fails
ALT_HOSTS=("127.0.0.1" "postgre_db")
BACKUP_DIR="/var/backups/postgresql"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/${DB_NAME}_backup_$DATE.sql"
LOG_FILE="/var/log/postgresql_backup.log"

# Create backup directory if it doesn't exist
sudo mkdir -p $BACKUP_DIR
sudo chown ubuntu:ubuntu $BACKUP_DIR

# Create log file if it doesn't exist
sudo touch $LOG_FILE
sudo chown ubuntu:ubuntu $LOG_FILE

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $LOG_FILE
}

log_message "🚀 Starting PostgreSQL backup for database: $DB_NAME"
log_message "📊 Using user: $DB_USER, host: $DB_HOST, port: $DB_PORT"

# Check if pg_dump is available
if ! command -v pg_dump &> /dev/null; then
    log_message "❌ pg_dump command not found. Please install postgresql-client"
    exit 1
fi

# Test database connection with multiple hosts
log_message "🔍 Testing database connection..."

# Function to test connection
test_connection() {
    local host=$1
    pg_dump -h $host -p $DB_PORT -U $DB_USER -d $DB_NAME --schema-only > /dev/null 2>&1
}

# Try primary host first
if test_connection $DB_HOST; then
    log_message "✅ Connected successfully to $DB_HOST"
else
    log_message "⚠️ Cannot connect to primary host: $DB_HOST"

    # Try alternative hosts
    CONNECTED=false
    for alt_host in "${ALT_HOSTS[@]}"; do
        log_message "🔄 Trying alternative host: $alt_host"
        if test_connection $alt_host; then
            log_message "✅ Connected successfully to $alt_host"
            DB_HOST=$alt_host
            CONNECTED=true
            break
        fi
    done

    if [ "$CONNECTED" = false ]; then
        log_message "❌ Cannot connect to database with any host."
        log_message "💡 Tried hosts: $DB_HOST, ${ALT_HOSTS[*]}"
        log_message "💡 Manual test: psql -h localhost -p $DB_PORT -U $DB_USER -d $DB_NAME"
        log_message "💡 Check if PostgreSQL port is exposed: netstat -tlnp | grep $DB_PORT"
        log_message "💡 Check Docker containers: docker ps | grep postgres"
        exit 1
    fi
fi

log_message "✅ Database connection successful"

# Create the backup
log_message "💾 Creating database backup..."
if pg_dump -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME > $BACKUP_FILE 2>/dev/null; then
    
    # Check if backup file has content
    if [ -s $BACKUP_FILE ]; then
        # Compress the backup
        gzip $BACKUP_FILE
        BACKUP_FILE="${BACKUP_FILE}.gz"
        
        # Get file size
        BACKUP_SIZE=$(du -h $BACKUP_FILE | cut -f1)
        
        log_message "✅ Backup completed successfully: $BACKUP_FILE"
        log_message "📦 Backup size: $BACKUP_SIZE"
        
        # Remove backups older than 7 days
        find $BACKUP_DIR -name "${DB_NAME}_backup_*.sql.gz" -mtime +7 -delete 2>/dev/null
        
        # Count remaining backups
        BACKUP_COUNT=$(find $BACKUP_DIR -name "${DB_NAME}_backup_*.sql.gz" 2>/dev/null | wc -l)
        log_message "🗑️ Cleaned up old backups. Total backups retained: $BACKUP_COUNT"
        
        # Show disk usage
        TOTAL_SIZE=$(du -sh $BACKUP_DIR | cut -f1)
        log_message "💽 Total backup directory size: $TOTAL_SIZE"
        
    else
        log_message "❌ Backup file is empty. Backup failed."
        rm -f $BACKUP_FILE
        exit 1
    fi
    
else
    log_message "❌ pg_dump command failed for database: $DB_NAME"
    rm -f $BACKUP_FILE
    exit 1
fi

log_message "🎉 Backup process completed successfully"

# Show recent backups
log_message "📋 Recent backups:"
ls -lah $BACKUP_DIR/${DB_NAME}_backup_*.sql.gz 2>/dev/null | tail -5 | while read line; do
    log_message "   $line"
done
